# 実装状況（v0.1〜v0.172）

基準: 公式ルール 2000.02.14版（『ポケモンカードオフィシャルブック2000』pp.306〜326 [P43]）、kyuura `71d1728938fb4c8fefde9b82779cdef74beb612d`（v0.128 から。v0.129 の種族の身長の写しは別に `9242b9be89be0f747279f39c11875d1ed61763ec`。v0.126〜v0.127 は `57d01f45cfb8b086d03dc0525b329cf6adeff69b`、v0.125 は `134a664c6adf67d5604148a31b58e1a7d26d4d6d`、v0.124 は `b9e7cff6d2b2c6b4539ec45e61bf453879adab3a`、v0.123 は `74b3ceb883dd815495d13b9987433fb14b36e44d`、v0.121〜v0.122 は `2fe0bc042ce187d191843819262f8036abbb343d`、v0.114〜v0.120 は `e519b99e2adcc6c2cd0998569ae5ee1101de6e89`、v0.97〜v0.113 は `73a169063463bbf7bcaa3137d70cbf9721d11534`、v0.69〜v0.96 は `7d3f4ca76c084774efb4ac6a1d3a943387e183c3`、v0.68 までは `ecb2d694e6280ec5dc9ddd2a8f709cea16a6b691`）。項目ごとの根拠は [ルールの仕様](rules-2000-02-14.md) にあります。v0.2 の前のレビューの結果は [review-v0.1.md](review-v0.1.md)、公開 API の評価は [api-review.md](api-review.md) にあります。

v0.2a は、v0.1 のルールと対戦の結果を変えずに、カード効果を実装するための構造を整えた版です（[アーキテクチャ](architecture-v0.2a.md)）。v0.2b は、その構造を使ってトレーナーカード 3 枚（マサキ・きずぐすり・ポケモンいれかえ）を実装した版です（[アーキテクチャ](architecture-v0.2b.md)、[原典照合](trainers-v0.2b.md)）。v0.2c は、プラスパワーと、場に残るトレーナー・有効期限・ダメージ計算の段階への効果の適用を加えた版です（[アーキテクチャ](architecture-v0.2c.md)、[原典照合](pluspower-v0.2c.md)）。v0.2d は、コイントスと、コインの結果でダメージが変わるワザ（ドードーの「みだれづき」）を加えた版です（[アーキテクチャ](architecture-v0.2d.md)、[コイントスの規定](coin-rules-v0.2d.md)、[みだれづき](coin-attacks-v0.2d.md)）。v0.2e は、ディフェンダーと、防御側のダメージ変更・相手の番にまたがる有効期限を加えた版です（[アーキテクチャ](architecture-v0.2e.md)、[原典照合](defender-v0.2e.md)）。v0.2f は、ワザで自分に与えるダメージと、同時のきぜつ（両方のプレイヤーのポケモンが 1 つのワザできぜつする）を、ピカチュウの「かじる」「でんげき」とともに加えた版です（[アーキテクチャ](architecture-v0.2f.md)、[自分へのダメージ](self-damage-v0.2f.md)、[同時のきぜつ](simultaneous-ko-v0.2f.md)、[ピカチュウ](pikachu-v0.2f.md)）。v0.3a は、特殊状態の共通基盤と「どく」、番と番のあいだのポケモンチェックを、ビードルの「どくばり」とともに加えた版です（[アーキテクチャ](architecture-v0.3a.md)、[特殊状態](special-conditions-v0.3a.md)、[ポケモンチェック](pokemon-check-v0.3a.md)、[ビードル](weedle-v0.3a.md)）。v0.3b は、ねむり・マヒと、それによるワザ・にげるの制限、ポケモンチェックの 3（ねむりのコイン）・4（マヒの回復）を、キャタピーの「いとをはく」・パラスの「ひっかく」「キノコのほうし」とともに加えた版です（[アーキテクチャ](architecture-v0.3b.md)、[ねむり・マヒ](sleep-paralysis-v0.3b.md)、[ポケモンチェック](pokemon-check-v0.3b.md)、[キャタピー・パラス](cards-v0.3b.md)）。v0.3c は、こんらんと、こんらん状態のポケモンのワザ（コイン・自分への 20 ダメージ）・にげる（コイン・エネルギー・同じ番の再宣言の制限）を、ロコンの「あやしいひかり」とともに加えた版です（[アーキテクチャ](architecture-v0.3c.md)、[こんらん](confusion-v0.3c.md)、[ワザ・ロコン](confusion-attacks-v0.3c.md)、[にげる](retreat-confusion-v0.3c.md)）。v0.3d は、カード・ルールを加えず、特殊状態 4 種類の総合検証・未解決の裁定の再調査・コインの前の検証・進化の準備の調査をした版です（[アーキテクチャ](architecture-v0.3d.md)、[総合検証](special-conditions-audit-v0.3d.md)、[未解決の裁定](unresolved-rulings-v0.3d.md)、[コインの前の検証](effect-preflight-v0.3d.md)、[進化の準備](evolution-readiness-v0.4.md)）。v0.4a は、たねポケモン → 1 進化ポケモンの進化（`EvolvePokemon`）を、パラセクト（パラスから進化）・ジュゴン（パウワウから進化）とともに加えた版です（[アーキテクチャ](architecture-v0.4a.md)、[進化のルール](evolution-rules-v0.4a.md)、[カード](evolution-cards-v0.4a.md)、[状態](evolution-state-v0.4a.md)）。v0.4b は、ワザによる持続する効果（番をまたいで残り、期限・ベンチ・進化・きぜつで消える）を、トランセル（キャタピーから進化）・コクーン（ビードルから進化）の「かたまる」とともに加えた版です（[アーキテクチャ](architecture-v0.4b.md)、[持続する効果](persistent-effects-v0.4b.md)、[かたまる](harden-v0.4b.md)、[ダメージ計算](persistent-damage-v0.4b.md)）。v0.4c は、1 進化ポケモン → 2 進化ポケモンの進化（たね・1 進化・2 進化の 3 枚で構成される 1 匹のポケモン）を、スピアー（コクーンから進化）の「ダブルニードル」「どくばり」とともに加えた版です（[アーキテクチャ](architecture-v0.4c.md)、[2 進化のルール](stage2-evolution-v0.4c.md)、[スピアー](beedrill-v0.4c.md)、[状態](stage2-state-v0.4c.md)）。v0.4d は、ワザの途中で相手プレイヤーの決定を待って同じワザを再開する処理（相手の強制交代）と、ワザが与えたダメージの結果を後の要素に渡して回復する処理を、バタフリー（トランセルから進化する 2 進化）の「ふきとばし」「メガドレイン」とともに加えた版です（[アーキテクチャ](architecture-v0.4d.md)、[強制交代](forced-switch-v0.4d.md)、[与えたダメージと回復](damage-drain-v0.4d.md)、[バタフリー](butterfree-v0.4d.md)）。v0.4e は、カード・ルールを加えず、v0.4a〜v0.4d の総合監査（組み合わせの表・不変条件・ログと書き出しの監査・前の版との比較・負荷・変異）と、見つけた不変条件の検出の漏れの修正、比較と負荷の道具をした版です（[総合監査](integration-audit-v0.4e.md)、[組み合わせの表](interaction-matrix-v0.4e.md)、[互換性](compatibility-v0.4e.md)、[未解決の範囲](unresolved-audit-v0.4e.md)、[アーキテクチャ](architecture-v0.4e.md)、[v0.5 の準備](v0.5-readiness.md)）。v0.5 は、ポケモンパワー（特殊能力）の基盤（`UsePokemonPower`・パワーの登録表）を、フシギバナの「エナジートランス」と、進化元のフシギダネ（やどりぎのタネ）・フシギソウ（つるのむち・どくのこな）とともに加えた版です（[アーキテクチャ](architecture-v0.5.md)、[ポケモンパワーの規定](pokemon-powers-v0.5.md)、[フシギバナ](venusaur-v0.5.md)、[フシギダネ・フシギソウ](bulbasaur-line-v0.5.md)、[エナジートランスの処理](energy-transfer-v0.5.md)、[確かめた結果](v0.5-verification.md)）。v0.6 は、カメックスのポケモンパワー「あまごい」（手札の「水」エネルギーカードを自分の場の「水」ポケモンにつける）とワザ「ハイドロポンプ」、進化元のゼニガメ・カメールを加えた版です（[原典の照合と裁定](rain-dance-v0.6.md)、[アーキテクチャ](architecture-v0.6.md)、[確かめた結果](v0.6-verification.md)）。v0.7 は、フーディンのポケモンパワー「ダメージスワップ」（自分の場のポケモンのダメージカウンターを、きぜつさせない範囲で自分の場の別のポケモンへのせかえる）とワザ「あやしいひかり」、進化元のケーシィ（ねんりき）・ユンゲラー（じこさいせい・ちょうねんりき）を加えた版です（[ダメージスワップの照合と裁定](damage-swap-v0.7.md)、[ケーシィ・ユンゲラー・フーディン](alakazam-line-v0.7.md)、[アーキテクチャ](architecture-v0.7.md)、[確かめた結果](v0.7-verification.md)）。v0.8 は、ベトベトンのポケモンパワー「かがくへんかガス」（常にはたらいていて宣言しない。場にいるかぎり、ほかのすべての特殊能力を使えなくし、その力も消す。ねむり・マヒ・こんらんのときは消える）とワザ「ヘドロこうげき」、進化元のロケット団のベトベター（どくガス・ねばりつく）を加えた版です（[かがくへんかガスの照合と裁定](chemical-gas-v0.8.md)、[ベトベター・ベトベトン](grimer-line-v0.8.md)、[常にはたらく効果](continuous-effects-v0.8.md)、[アーキテクチャ](architecture-v0.8.md)、[確かめた結果](v0.8-verification.md)）。v0.9 は、化石の秘密のゴーストのポケモンパワー「とうめい」（ワザによってダメージや効果を受けるときに自動的にはたらき、コインが「おもて」なら、そのダメージと効果を受けない。ねむり・マヒ・こんらんのときは消える）とワザ「あくむ」、進化元の化石の秘密のゴース（したでなめる・エナジーへんかん）を加えた版です（[とうめいの照合と裁定](transparency-v0.9.md)、[ゴース・ゴースト](haunter-line-v0.9.md)、[自動的にはたらく特殊能力](automatic-powers-v0.9.md)、[アーキテクチャ](architecture-v0.9.md)、[確かめた結果](v0.9-verification.md)）。v0.10 は、カイリキーのポケモンパワー「はんげき」（相手のワザによってダメージを受けたときに自動的にはたらき、それによってきぜつしても、ダメージを与えたポケモンに弱点・抵抗力に関係なく 10 ダメージ。ダメージを受けるとき、すでにねむり・マヒ・こんらんならはたらかない）とワザ「ちきゅうなげ」、進化元のゴーリキー（からてチョップ・じごくぐるま）を加えた版です（[はんげきの照合と裁定](counterattack-v0.10.md)、[ワンリキー・ゴーリキー・カイリキー](machamp-line-v0.10.md)、[ダメージを受けたあとにはたらく特殊能力](post-damage-powers-v0.10.md)、[アーキテクチャ](architecture-v0.10.md)、[確かめた結果](v0.10-verification.md)）。それぞれの状況は [v0.2a の章](#v02a-で加えた構造)・[v0.2b の章](#v02b-で加えたものトレーナー)・[v0.2c の章](#v02c-で加えたものプラスパワー)・[v0.2d の章](#v02d-で加えたものコイントスとみだれづき)・[v0.2e の章](#v02e-で加えたものディフェンダー)・[v0.2f の章](#v02f-で加えたもの自分へのダメージと同時のきぜつ)・[v0.3a の章](#v03a-で加えたもの特殊状態どくポケモンチェック)・[v0.3b の章](#v03b-で加えたものねむりマヒポケモンチェックの-34)・[v0.3c の章](#v03c-で加えたものこんらん)・[v0.3d の章](#v03d-で確かめたこと特殊状態の総合検証未解決の裁定)・[v0.4a の章](#v04a-で加えたもの進化-たねポケモン--1-進化ポケモン)・[v0.4b の章](#v04b-で加えたものワザによる持続する効果とかたまる)・[v0.4c の章](#v04c-で加えたもの2-進化とスピアー)・[v0.4d の章](#v04d-で加えたもの相手の強制交代与えたダメージによる回復バタフリー)・[v0.4e の章](#v04e-で確かめたことv04av04d-の総合監査)・[v0.5 の章](#v05-で加えたものポケモンパワーとフシギバナ)・[v0.6 の章](#v06-で加えたものあまごいとカメックス)・[v0.7 の章](#v07-で加えたものダメージスワップとフーディン)・[v0.8 の章](#v08-で加えたものかがくへんかガスとベトベトン)・[v0.9 の章](#v09-で加えたものとうめいとゴースト)・[v0.10 の章](#v010-で加えたものはんげきとカイリキー)・[v0.11 の章](#v011-で加えたものこんじょうとサカキのカイリキー) にあります。

カードデータの方針（2026-10-15 から。[card-data-policy.md](card-data-policy.md)）: これから加えるカードは、kyuura の `data/cards.json` を信頼できる基本データとして採用し（`kyuura_engine/data/card_sources.json`）、すでに記録された最新の説明・エラッタ・裁定にしたがいます。外部照合は pcg-search.com で行い、ガイドブックの読み直しは通常の手順に入れません。2026-10-14 までに登録したカード（70 枚）は、どれも『オフィシャルブック2000』と照合した記録（`card_verification.json`。履歴）で登録しています。採用の記録で登録したカードは、v0.29 のポケモン 14 枚です（[existing-effect-pokemon-v0.29.md](existing-effect-pokemon-v0.29.md)。v0.28 の 10 枚は過去の照合の記録で登録した）。

状態の区分:

- **実装済み・テスト済み**: コードがあり、その規定を確かめる自動テストがある
- **実装済み・テスト限定**: コードはあるが、対応カードでは起こらないため、手順を直接呼ぶテストか、テストがない
- **部分対応**: 原典で確定した場合は実装し、原典で決められない場合は `UnsupportedError` で止める
- **未実装**: コードがない（受け取ったら `UnsupportedError`、またはデッキに入れられない）
- **原典未確認**: 原典（誌面）で確かめていない、または確かめきれていない
- **裁定が未解決**: 原典を読んでも決められない

## 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| デッキ 60 枚ちょうど | p.308 | test_deck.py `DeckSizeTest` |
| 同じ名前 4 枚まで（基本エネルギーは制限なし、名前で数える） | p.308 | test_deck.py `SameNameTest` |
| たねポケモンが必須（v0.114 から、ベイビィポケモンカードかたねポケモンカード） | p.308 | test_deck.py `BasicPokemonTest`・test_baby_rules_evolution_v0_114.py `DeckSetupTest` |
| 手札 7 枚 | p.308 | test_setup.py `test_opening_hand_is_seven` |
| たねポケモンがなければ切り直し、来るまでくりかえす（v0.114 から、ベイビィポケモンカードもたねポケモンカードと同じに数える） | p.308 | test_setup.py `test_hand_keeps_basic_pokemon`、`MulliganTest`・test_baby_rules_evolution_v0_114.py `DeckSetupTest` |
| 切り直し 1 回ごとに相手が最大 2 枚引ける（サイドの後、0〜2 枚を選べる） | p.308 | test_setup.py `test_opponent_may_draw_up_to_two_per_mulligan_after_prizes` |
| 両方が同時に切り直したら、どちらも引かない（回数が同じ場合） | p.308 | test_setup.py `test_no_draw_when_both_players_had_no_basic` |
| 対戦準備: バトル場 1 匹、ベンチ 5 匹まで（出さなくてもよい） | p.308 | test_setup.py `PlacementTest` |
| サイド 6 枚（山札の上から、両方がポケモンを出した後） | p.308 | test_setup.py `test_six_prizes_from_top_of_deck_after_both_placed` |
| ジャンケンで勝った人が先攻 | p.308 | test_setup.py `test_janken_winner_goes_first` |
| 番の最初に必ず 1 枚引く（先攻の最初の番も） | p.309 | test_turns.py `DrawTest` |
| ベンチに出す（5 匹まで、1 番に何匹でも） | p.309、p.313 | test_turns.py `BenchTest` |
| エネルギーは 1 番に 1 枚、自分のポケモン（バトル場・ベンチ）に | p.310 | test_turns.py `EnergyTest` |
| にげる（エネルギーをトラッシュ、1 番に何度でも、控えがいなければ不可、ダメージ・エネルギーはいっしょに移動） | pp.310〜311 | test_turns.py `RetreatTest` |
| ワザ: 必要なエネルギー（無色はどの色でも）、ついたままのエネルギー、使ったら番が終わる | p.309、p.320 | test_turns.py `AttackTest` |
| 先攻の最初の番もワザを使える | 本文に制限の規定がない | test_turns.py `test_first_player_may_attack_on_first_turn` |
| 相手の番には操作できない | p.309 | test_turns.py `TurnOwnershipTest` |
| ダメージ計算（基本 → 弱点 ×2 → 抵抗力 −30、0 以下は 0） | p.315、p.319、p.321 | test_combat.py `DamageTest` |
| ダメージの蓄積 | p.319 | test_combat.py `test_damage_accumulates` |
| きぜつ（HP 以上、ダメージを受けたとき）、ポケモンとエネルギーをトラッシュ | p.319、p.323 | test_combat.py `KnockOutTest` |
| サイドを 1 枚選んで取る | p.312、p.323 | test_combat.py `test_attacker_takes_one_prize` |
| ベンチからバトル場に出す | p.313、p.323 | test_combat.py `test_defender_promotes_from_bench_then_turn_passes` |
| サイドを取り終えて勝ち | p.311、p.323 | test_combat.py `test_taking_last_prize_wins`、test_integration.py |
| バトル場に出せるポケモンがいなくて負け | p.311、p.313 | test_combat.py `test_no_pokemon_to_promote_loses`、test_integration.py |
| 番の最初に山札がなくて負け（最後の 1 枚を引いた段階では負けではない） | p.309、p.311、p.312 | test_combat.py、test_integration.py `test_game_lost_by_deck_out` |
| 勝敗の表（同時に満たした条件の数で決める） | p.311 | test_judge.py（表の 9 行）、test_simultaneous_ko.py `WinTableTest`（v0.2f: 9 行すべてを対戦の中の同時のきぜつで） |
| 両方の対戦ポケモンが同時にきぜつしたら、番でないプレイヤーが先に出す（v0.2f から対戦の中で起こる） | pp.323〜324 | test_combat.py `SimultaneousKnockOutOrderTest`、test_simultaneous_ko.py `BothKnockedOutTest`・`PromotionOrderOnOpponentTurnTest`、test_pikachu_games.py |
| サドン・デスになったことの判定（v0.2f から対戦の中で起こる。延長戦は v0.134 から `StartSuddenDeath` で始める。[sudden-death-v0.134.md](sudden-death-v0.134.md)） | p.311、p.324 | test_judge.py、test_simultaneous_ko.py `WinTableTest`、test_pikachu_games.py `GoldenSuddenDeathGameTest`、test_sudden_death_v0_134.py |
| 不正な操作で状態が変わらない | — | test_turns.py `IllegalCommandsDoNotChangeStateTest`、test_setup.py |
| 同じデッキ・seed・操作列なら同じ結果、状態が共有されない | — | test_reproducibility.py |
| 未対応のカード・ワザ・操作を黙って処理しない | — | test_cards.py `ClassificationTest`、test_deck.py `SupportedCardsTest`、test_combat.py `UnsupportedAttackTest`、test_turns.py `UnsupportedActionsTest` |
| 60 枚のデッキで対戦開始から勝敗が決まるまで | — | test_integration.py `FullGameTest` |
| カードの保存則と場の形（すべての状態遷移の後に `apply_command` が検査する） | — | test_state_integrity.py `InvariantDetectionTest`・`ApplyCommandIntegrityTest`、ほかのすべてのテスト |
| 段階ごとに受け付けるコマンド以外は通らない | — | test_state_integrity.py `PhaseCommandMatrixTest` |
| 相手のカード・ポケモンを自分のものとして指定できない | — | test_state_integrity.py `OpponentCardsTest` |
| でたらめなコマンドで状態が壊れない | — | test_state_integrity.py `RandomCommandPropertyTest` |
| 乱数の固定値（Python 3.11・3.12・3.13 で同じ） | — | test_reproducibility.py `GoldenValueTest`・`GlobalRandomTest` |
| HALTED は終端で、状態は壊れていない | p.308 | test_setup.py `test_halted_state_is_consistent_and_terminal` |

## 実装済み・テスト限定

| 項目 | 根拠 | 状況 |
|---|---|---|
| ポケモンチェック | p.323 | v0.1〜v0.2f では処理することがなかった（ログに残すだけ）。v0.3a でどくのダメージ・きぜつ、v0.3b でねむりのコイン（3）・マヒの回復（4）を処理する。こんらんはポケモンチェックで何もしない（v0.3c）（[v0.3a の章](#v03a-で加えたもの特殊状態どくポケモンチェック)・[v0.3b の章](#v03b-で加えたものねむりマヒポケモンチェックの-34)）。1（指示されたこと）は対応カードにない |
| ワザのダメージ計算の 2・6・8 段階 | p.321 | 段階の位置だけ。対応カードにそれらの効果がない（5 段階はプラスパワー v0.2c、7 段階はディフェンダー v0.2e） |

## 未実装

ルールにはあるが、まだないものです。対応するカードはデッキに入れられず（UNSUPPORTED_CARD）、対応する操作は `UnsupportedError` になります。

- 進化に関わるポケモンパワー・トレーナーのうち、登録していないもの（ベイビィポケモンからの進化は v0.114 で対応した。[v0.114 の章](#v0114-ベイビィポケモン-13-枚ベイビィの共通のルールベイビィからの進化)。退化は v0.50 でミュウの「たいかビーム」・退化スプレーとともに対応した。[v0.50 の章](#v050-で加えたもの退化の共通の処理とミュウ退化スプレー)。たねポケモン → 1 進化は v0.4a、1 進化 → 2 進化は v0.4c で対応した。2 進化のカードはスピアー（v0.4c）・バタフリー（v0.4d）・フシギバナ（v0.5）・カメックス（v0.6）・フーディン（v0.7）・カイリキー（v0.10）だけ）。
- 特殊状態のうち、ポケモンチェックの 1、特殊などく、特殊状態を回復するカード（どく・ねむり・マヒ・こんらんとこんらんのコインは v0.3a〜v0.3c で対応した）
- ポケモンパワー（特殊能力）のうち、フシギバナの「エナジートランス」（v0.5）・カメックスの「あまごい」（v0.6）・フーディンの「ダメージスワップ」（v0.7）・ベトベトンの「かがくへんかガス」（v0.8。常にはたらく）・ゴーストの「とうめい」（v0.9。自動的にはたらく）・カイリキーの「はんげき」（v0.10。ダメージを受けたときに自動的にはたらく）・サカキのカイリキーの「こんじょう」（v0.11。きぜつするときに使える）・R団のファイヤーの「ふしちょう」（v0.12。きぜつしたときに使える）のほか。「とうめい」「はんげき」のほかの自動的にはたらく特殊能力（［ショックボム］・［わるいねぞう］など）、こんじょうのほかのきぜつするとき・ふしちょうのほかのきぜつしたときに使える特殊能力、かがくへんかガスのほかの常にはたらいている特殊能力、回数の制限のある特殊能力、かがくへんかガスのほかの特殊能力を止める効果（まきちらせ！ベトベトガス・ふしぎなガスなど期限のあるもの）、相手の番・ポケモンチェックに使う特殊能力、決定を出す特殊能力（[architecture-v0.5.md](architecture-v0.5.md) 9 章・[architecture-v0.6.md](architecture-v0.6.md) 12 章・[architecture-v0.7.md](architecture-v0.7.md) 13 章・[architecture-v0.8.md](architecture-v0.8.md) 14 章・[architecture-v0.9.md](architecture-v0.9.md) 14 章・[architecture-v0.10.md](architecture-v0.10.md) 17 章・[architecture-v0.11.md](architecture-v0.11.md) 16 章・[architecture-v0.12.md](architecture-v0.12.md) 16 章）。登録のないパワーを持つカードはデッキに入らず、使用は `UNSUPPORTED_POKEMON_POWER`
- トレーナーカード（v0.2b・v0.2c・v0.2e で対応した 5 枚と、v0.19 のオーキドはかせ・v0.21 の突風・v0.22 のパソコン通信・v0.23 のエネルギー回収・v0.24 のポケモン交換おじさん・v0.25 のポケモン育て屋さんのほか。スタジアムは v0.57 で 14 枚に対応した。[v0.57 の章](#v057-で加えたものスタジアム-14-枚と共通の処理)）、ポケモンのどうぐなど（ダメージ計算の 5 段階のプラスパワーは v0.2c、7 段階のディフェンダーは v0.2e で対応。2・6・8 段階の効果を持つカードはない）
- 特殊エネルギー（悪・鋼、無色2個エネルギーなど）
- 効果のあるワザ（説明文のあるワザ、「+」「−」「×」のダメージ、コインを投げるワザ、ベンチへのダメージ、エネルギーをトラッシュするワザ）。v0.2d で対応したのはドードーの「みだれづき」（コイン 2 枚の「おもて」の数×10）、v0.2f で対応したのはピカチュウの「でんげき」（「うら」なら自分にも 10）だけ。ほかの自分へのダメージのワザ（エレブー「かみなりパンチ」、サンダー「かみなり」など）は未照合・未登録。v0.3a 以降に加えたワザは各版の章（エネルギーをトラッシュするワザは、ユンゲラーの「じこさいせい」（v0.7）だけ）
- ワザによる持続する効果のうち、「かたまる」（v0.4b）・「ほのおのかべ」（v0.12）・「こうらがえし」（v0.13）のほか（「クロスカウンター」などのほかの相手の番ではたらく効果、相手に与える「すなかけ」（v0.36 で対応した）「からまるいと」、ほかの自分に与える効果、カウンター・マーカーをのせるタイプ、「効果を受けない」状態）、マーカーとカウンター、変身、ポケモンいれかえ以外の入れ替えの効果（ふきとばしなど）、バトル場をはなれられないポケモン
- 同じタイミングで起こったことの順番を番のプレイヤーが決める処理（p.325）。同時のきぜつで両方がサイドを取る順番は、選ばせずに番のプレイヤーから取る（どちらの順でも結果が同じため。[simultaneous-ko-v0.2f.md 5 章](simultaneous-ko-v0.2f.md)）。「ふしちょう」とサイド・勝ち負け・バトル場に出すの順番も、選ばせずに正規化している（[post-knockout-powers-v0.12.md 3 章](post-knockout-powers-v0.12.md)）
- 同じ段階に複数のダメージ変更効果があるときに、プレイヤーが計算の順番を選ぶ処理（原文で決まっている: 2・5・6 段階はワザを使うプレイヤー、7・8 段階はワザを受けるプレイヤー。p.321〜322）
- サドン・デスの延長戦（サイド 1 枚でやり直す。v0.134 で実装した。[sudden-death-v0.134.md](sudden-death-v0.134.md)）
- 旧裏の複数の時期のルールの切り替え（`RuleSet` は 2000.02.14版だけ）
- 公式大会のレギュレーション（サイド 4 枚など）
- 合法手の一覧（U7）。v0.160 で U7-1（決定への回答・番を終える）だけを実装した（[legal-actions-u7-1.md](legal-actions-u7-1.md)）。ほかは仕様案だけ（[legal-actions-api-design.md](legal-actions-api-design.md)・[legal-actions-api-implementation-plan.md](legal-actions-api-implementation-plan.md)。実装の識別の新しい方式の設計は [implementation-identity-design.md](implementation-identity-design.md)。状態のスナップショットの保存・復元は v0.157 で S1〜S4・S6 を、v0.158 で完全な再現用記録との接続の S5 を実装した。[state-snapshot-v0.158.md](state-snapshot-v0.158.md)・[state-snapshot-v0.157.md](state-snapshot-v0.157.md)・[state-snapshot-design.md](state-snapshot-design.md)。閲覧用記録は v0.155 で実装した。[view-record-v0.155.md](view-record-v0.155.md)。記録の再実行による再現は v0.154 で実装した。[replay-run-v0.154.md](replay-run-v0.154.md)。完全な再現用記録の収集と構造の検証は v0.153 で実装した。[replay-record-v0.153.md](replay-record-v0.153.md)。診断の型とコマンド実行結果のアダプタは v0.152 で実装した。[diagnostics-adapter-v0.152.md](diagnostics-adapter-v0.152.md)）（未承認。[diagnostics-replay-api-design.md](diagnostics-replay-api-design.md)・[実装計画](diagnostics-replay-api-implementation-plan.md)）
- 画面、AI、通信（隠れた情報の管理は、v0.47 でプレイヤーに渡す観測 `observe`・`visible_log` を加えた。状態とログは内部の完全な記録のまま。[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 5.1 節）

## 原典未確認

| 事項 | 状況 |
|---|---|
| 照合はスキャンによる | 公式ルールとカードのページは Internet Archive のスキャン [J38] を画像で読んだ。印刷物の実物は確かめていない |
| 先攻の最初の番にワザを使えること | 本文（pp.306〜325）を画像で通読した範囲では制限の規定がない（最初の番の規定は進化だけ、p.310）。規定がないことの確認なので、読み落としの可能性は残る。kyuura は当時の資料から「制限しない」と判断している（first_turn_actions） |
| ポニータ（PMCG1-016）のワザ名 | kyuura は「けりとばす」、『オフィシャルブック2000』p.75 は「けとばす」。どちらが第1弾の印刷どおりかは未確認（[カードデータの由来](data-provenance.md)） |
| 参照カード（v0.68 からはない。v0.67 までは PMCG6-023 キョウのベトベトン（v0.68 で、v0.17c の照合の記録で登録して対応にした）。v0.54 までは PMCG1-075 いいきずぐすりも（v0.55 で対応にした）。v0.44 までは PMCG1-047 第1弾のゴーストも（v0.45 で対応にした）。v0.36 までは PMCG3-003 化石の秘密のベトベターも（v0.37 で対応にした）。v0.30 までは PMCG1-021 リザードンも（v0.31 で対応にした）。v0.4e までは PMCG1-011 フシギバナ、v0.5 では PMCG1-032 カメックス、v0.6 では PMCG1-049 フーディン、v0.10 では PMCG6-061 サカキのカイリキー。どれも照合して対応にした） | 対戦には使わないので、『オフィシャルブック2000』と照合していない（リザードン（PMCG1-021）は v0.7 で照合していない（v0.31 で kyuura データの採用で対応にした。ガイドブックとは照合していない）。化石の秘密のベトベター（PMCG3-003）は v0.8 で p.47 と照合したが、「ちいさくなる」が未実装なので参照カードのまま。第1弾のゴースト（PMCG1-047）は v0.9 で p.160 の見出しと「ワザ」欄を照合したが、「ゆめくい」（ワザの失敗）が未実装なので v0.44 まで参照カードだった（v0.45 で、その照合の記録の最新の説明で登録して対応にした）。PMCG1-014 ヒトカゲは、v0.2a で「ひっかく」を登録するために p.63 と照合した（v0.30 で「ひのこ」を kyuura の RUL-ENERGY-DISCARD-ATTACKS の最新の説明で登録し、対戦用にした。参照カードではなくなった）。きずぐすりは v0.2b、ドードー（PMCG1-061）は v0.2d で対戦用に移し、p.254・p.231 と照合した） |
| トレーナー 3 枚の図版の版 | p.254 のきずぐすり・ポケモンいれかえの図版には番号（⑦・⑲）があり、第1弾の版ではない可能性が高い。どの版の文面かは確かめていない。処理は最新の説明にしたがうので影響しない |
| 先攻の最初の番にトレーナーを使えること | ワザと同じく、本文に制限の規定がないことの確認（読み落としの可能性は残る）。kyuura first_turn_actions |
| 基本エネルギーの名前 | p.318 は基本エネルギーカードに名前が書かれていないとする。名前（「炎エネルギー」など）は kyuura の値をそのまま使っている（同じ名前の枚数制限の対象外なので処理には影響しない） |
| 『オフィシャルブック2000』の図版が第1弾の初版と同じ印刷か | 確かめていない |
| ネオのスターターパックの「遊びかた説明書」 | 公式ルール 2000.02.14版はこの説明書を「さらにくわしくした内容」とする（p.307）。説明書の本文は読めていない（kyuura の open_questions） |

## 裁定が未解決

原典を読んでも決められなかったものです。同時のきぜつの順番と、同じ段階のダメージ変更効果の順番は、原文で決まることを確かめました（[ルールの仕様 6章](rules-2000-02-14.md#6-曖昧になりうる処理の確認結果)）。

| 事項 | v0.1 の扱い |
|---|---|
| 両方が同時に切り直したあと、片方だけがさらに切り直したときの補償（切り直しの回数が違う場合） | 対戦を止める（`Phase.HALTED`、`UNRESOLVED_MULLIGAN_COMPENSATION`）。test_setup.py `test_unequal_mulligans_after_both_mulliganed_is_halted` |
| サドン・デスの延長戦の手順の細部（ジャンケン・切り直しのやり直し、ほかの勝利条件の扱い） | v0.134 で読み方を決めた（ジャンケン・切り直しからやり直す。勝ち負けは通常の勝利条件と p.311 の表。実装上の読み方。[sudden-death-v0.134.md](sudden-death-v0.134.md) 2.1 節） |
| きずぐすり: 自分の場にダメージカウンターののったポケモンがいないときに使えるか（v0.2b） | `PlayTrainer` を `UnsupportedError`（`UNRESOLVED_POTION_WITHOUT_DAMAGE`）で拒否。カードは手札に残る。test_trainers.py `test_no_damaged_pokemon_is_unresolved` |
| きずぐすり: ダメージカウンターののっていないポケモンを選べるか（v0.2b） | 選ぶと `UnsupportedError`（`UNRESOLVED_POTION_UNDAMAGED_TARGET`）。決定は残る。test_trainers.py `test_undamaged_target_is_unresolved` |
| ポケモンいれかえ: 控えポケモンがいないときに使えるか（v0.2b） | `PlayTrainer` を `UnsupportedError`（`UNRESOLVED_SWITCH_WITHOUT_BENCH`）で拒否。test_trainers.py `test_no_bench_is_unresolved` |
| パソコン通信: 山札が 0 枚のときに使えるか（v0.22。CS6） | `PlayTrainer` を `UnsupportedError`（`UNRESOLVED_COMPUTER_SEARCH_EMPTY_DECK`）で拒否（使うための条件の確認のあと。カードは手札に残る）。使うための条件は手札のトラッシュだけで、山札から選び出せないときの扱いは p.260・p.310・p.312 に書かれていない。test_computer_search_v0_22.py `test_empty_deck_is_unresolved_and_checked_after_the_condition` |
| エネルギー回収: 使う前の自分のトラッシュに基本エネルギーカードがないときに使えるか（v0.23。ER10） | `PlayTrainer` を `UnsupportedError`（`UNRESOLVED_ENERGY_RETRIEVAL_WITHOUT_TARGET`）で拒否（使うための条件の確認のあと。カードは手札に残る）。トラッシュする手札が基本エネルギーカードでも、そのカードは選べない（ER7）ので対象は生じない。残りの説明の対象がないときの扱いは p.257・p.310 に書かれていない。test_energy_retrieval_v0_23.py `test_no_basic_energy_in_the_discard_is_unresolved` |
| エネルギー回収: 選べる基本エネルギーカードがあるのに 0 枚を選べるか（v0.23。ER9） | 決定（`retrieve_energy`）で 0 枚を選ぶと `UnsupportedError`（`UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE`）。決定は待ったまま（1 枚以上を選び直せる）、段階 1 のトラッシュは取り消さない。「最大2枚」が 0 枚を含むかが p.257 に書かれていない（エナジーへんかんの H4 と同じ言い回しの、別のカードの問い）。test_energy_retrieval_v0_23.py `test_zero_cards_is_unresolved_and_keeps_the_decision` |
| 突風: 相手に控えポケモンがいないときに使えるか（v0.21。GW5） | `PlayTrainer` を `UnsupportedError`（`UNRESOLVED_GUST_WITHOUT_OPPONENT_BENCH`）で拒否。カードは手札に残る。第1弾の印刷の文面の「相手に控えがいない場合は使えない」は最新の説明（p.255）にないので使わない。test_gust_v0_21.py `test_opponent_without_bench_is_unresolved` |
| ポケモンチェックの「どく」で、両方のプレイヤーのポケモンがきぜつする（v0.3a） | v0.252 まではダメージを与える前に対戦を止めた（`Phase.HALTED`、`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`）。v0.253 から、1 の「指示されたこと」がなく 2 の「どく」だけで両方がきぜつするなら、実装解釈として両方にダメージを与えていっしょにきぜつさせる（サイドの順は番を終えたプレイヤーが選ぶ・勝ち負けは既存の判定・交代は次の番のプレイヤーから。[v0.253](pokemon-check-double-knockout-v0.253.md)）。1 の「指示されたこと」がある盤面・ふしちょうの問い（P19・P32）に当たる盤面は今までどおり止める。test_pokemon_check.py `DoubleKnockOutTest`・test_pokemon_check_double_knockout_v0_253 |
| 特殊などく状態の重ね方（通常のどくのポケモンが特殊などくを受ける、特殊などく同士。v0.3a） | 特殊などくの効果は未実装（起こらない） |
| ポケモンチェックで、両方の対戦ポケモンがねむり状態のときのコインの順番（v0.3b） | コインを投げる前に対戦を止める（`Phase.HALTED`、`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`）。v0.3b の対応カード（パラス）では起こらなかったが、v0.17b から自分をねむりにするワザ（たおれこむ・v0.18c のぐうたらこうげき）で起こる（rocket-snorlax-v0.17b.md の Z29。v0.18 のストレス実行で 2 回。v0.18-verification.md 6.2）。test_pokemon_check_v0_3b.py `BothAsleepTest`・test_rocket_snorlax_v0_17b.py `test_both_actives_asleep_halts_the_pokemon_check` |
| マヒ状態のポケモンが再びマヒの効果を受けたときに、回復する番が最初の番とあとの番で違う場合（v0.3b） | `UnsupportedError`（`UNRESOLVED_REPARALYSIS_RECOVERY_TURN`。コインの前）。回復する番が同じなら処理する。対応カード（キャタピー）では起こらない。test_sleep_paralysis.py `test_reparalysis_with_a_different_recovery_turn_is_unresolved` |
| こんらんしたワザの 20 ダメージに、ワザを使うポケモンについているプラスパワー・ディフェンダーを計算するか（v0.3c） | ついていれば、こんらんのコインを投げる前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`）で拒否。自然な対戦 36 局で 2 回起こった。test_confusion_attacks.py `UnresolvedModifierTest`。v0.46 から、こんらん状態のワザを使うポケモンの 20 に当てはまりうる常にはたらく特殊能力（くつろぐかおり・きょうぼう・なぞのかべ・ふしぎなバリアー）がはたらいているときも同じコードで止める（理由の文に特殊能力の名前。[continuous-powers-v0.46.md](continuous-powers-v0.46.md) 4.3・4.4 節） |
| 「にげる」に失敗したあとベンチに戻り（こんらんが消え）、同じ番にバトル場に戻ったポケモンが「にげる」を宣言できるか（v0.3c） | `Retreat` を `UnsupportedError`（`UNRESOLVED_RETREAT_AFTER_CONFUSION_CLEARED`。エネルギー・コインの前）で拒否。次の番には宣言できる。test_confusion_retreat.py `test_failed_pokemon_back_in_the_battle_field_is_unresolved` |
| ワザの説明にコスト（エネルギーのトラッシュなど）があるワザで、こんらんの「うら」のときにコストを払うか（v0.3c） | 対応カードにない（決めていない。そのワザを加えるときに照合する）。v0.31: 炎エネルギーカードをトラッシュして大きなダメージを与えるワザは RUL-ENERGY-DISCARD-ATTACKS（ワザの効果。「うら」ならトラッシュしない）。「はがしてすてる」のほかのワザ（ほのおのうず・10まんボルト・バリアー・やまやき・ゴミあさり）は決められないので、こんらん状態で使うときだけ宣言のあとに `UNRESOLVED_DISCARD_ENERGY_TIMING` で止める（HC1）。v0.240: ゴースの［みちづれ］だけは、こんらんのコインのあとの効果としてトラッシュする（プレイ用のエンジンの実装解釈。[v0.240](destiny-bond-confusion-effect-v0.240.md)） |
| 進化したあとの HP が、のっているダメージ以下になる場合（きぜつするか・いつ判定するか）（v0.4a） | `EvolvePokemon` を `UnsupportedError`（`UNRESOLVED_EVOLUTION_HP`）で拒否（状態を変える前）。対応カード（パラセクト・ジュゴン）は HP が増えるので起こらない。v0.4c のコクーン（HP 80）→ スピアー（HP 80）は HP が同じで、きぜつしていないコクーンでは起こらない（2 進化でも同じ止め方。HP 70 にしたテスト専用のスピアーで確かめた）。test_evolution_v0_4a.py `test_damage_at_or_above_the_new_hp_is_unresolved`・test_stage2_v0_4c.py `test_same_hp_evolution_and_the_unresolved_hp_case` |
| あまごいでつけたあと、その番にまだ手札からつける通常の操作をしていないときの、通常の操作（v0.6。p.310「1回の自分の番ごとに1枚だけ」にあまごいでつけたカードを数えるか） | カードを動かす前に `AttachEnergy` を `UnsupportedError`（`UNRESOLVED_ATTACH_AFTER_POWER_ATTACH`）で拒否（ほかの確認がすべて通ったあと）。状態・乱数・ログは変わらない。次の自分の番には通常の操作ができる。通常の操作でつけたあとのあまごいは使える（どちらの読み方でも同じ。R12）。自然な対戦 80 局で 17 回止めた。test_rain_dance_v0_6.py `test_attaching_from_hand_after_rain_dance_is_not_decided`・test_unresolved_boundaries_v0_4e.py `AttachAfterPowerAttachBoundaryTest`（[rain-dance-v0.6.md](rain-dance-v0.6.md) の R13） |
| 「とうめい」がはたらいているゴーストに「ダメージ → ワザを使う側のコイン → 相手を特殊状態にする」ワザを使い、ダメージの要素の「とうめい」が「おもて」になったあと、そのワザのコイン（受けないポケモンへの効果だけを決める）を投げるか（v0.9） | ダメージの要素の最終ダメージが 0 より大きい（「とうめい」のコインを投げうる）とき、ワザの宣言・こんらんのコインの前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_EVADED_EFFECT_COIN`）で拒否。状態も乱数も変わらない。最終ダメージが 0 なら止めない。自然な対戦 80 局で 43 回止めた。test_transparency_v0_9.py `EvadedEffectCoinTest`・`CoinIndependenceTest`・test_unresolved_boundaries_v0_4e.py `EvadedEffectCoinBoundaryTest`（[transparency-v0.9.md](transparency-v0.9.md) の T19b） |
| ゴースの「エナジーへんかん」で、トラッシュにエネルギーカードがあるのに 0 枚を選べるか（v0.9。「最大2枚」が 0 枚を含むか） | 決定で 0 枚を選ぶと `ResolveDecision` を `UnsupportedError`（`UNRESOLVED_RECOVER_ZERO_ENERGY`）で拒否。決定は待ったまま（1 枚以上を選び直せる）。test_haunter_line_v0_9.py `test_zero_cards_is_unresolved`・test_unresolved_boundaries_v0_4e.py `RecoverZeroEnergyBoundaryTest`（[haunter-line-v0.9.md](haunter-line-v0.9.md) の H4） |
| 1 つのワザで、複数の「とうめい」のポケモンがダメージや効果を受けるときのコインの順番（v0.9） | 対応カードにベンチ・複数のポケモンにダメージや効果を与えるワザがないので起こらない（決めていない。そのワザを加えるときに、コインの前に止める処理を加える。[transparency-v0.9.md](transparency-v0.9.md) の T27）。v0.31: カツラのリザードの「やきはらう」などで起こるので、ワザの宣言の前に `UnsupportedError`（`UNRESOLVED_TRANSPARENCY_COIN_ORDER`）で止める（[held-cards-v0.31.md](held-cards-v0.31.md) 5 章） |
| カイリキーがワザのダメージできぜつし、ワザを使ったポケモンが「はんげき」のダメージできぜつする（「はんげき」がなければきぜつしない）とき、2 匹が「同時に「きぜつ」した」ことになるか（v0.10。p.324 の「1つのワザや特殊能力などによって引き起こされることがら」に、ワザがはたらかせた特殊能力のダメージが含まれるか） | ワザの宣言・こんらんのコインの前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT`）で拒否（コインのどの結果でもその場合になりうるとき）。状態・乱数・ログは変わらない。勝者を推測で決めない。自然な対戦 80 局で 1 回、ストレス実行 400 局で 21 回起こった。test_counterattack_v0_10.py `test_both_knocked_out_by_counter_is_unresolved`・`CoinIndependenceTest`・test_unresolved_boundaries_v0_4e.py `CounterattackDoubleKnockoutBoundaryTest`（[counterattack-v0.10.md](counterattack-v0.10.md) の C18）。v0.243 から、双方のきぜつとサイドを反映して勝ちの条件を満たすのが片方のプレイヤーだけなら止めず、同じきぜつの処理で扱う（v0.239 の［みちづれ］と同じ読み S。プレイ用のエンジンの実装解釈。番のプレイヤーがサイドを取る順番を選び、負ける側もサイドを取る。同じきぜつの判定ではたらくほかの効果があれば止める。[v0.243](c18-one-side-win-v0.243.md)）。v0.244 から、どちらも満たさない場合も止めず、双方がサイドを取り、双方がバトル場に出して続ける（同じ読み S。[v0.244](c18-no-win-v0.244.md)）。v0.245 から、双方が満たす場合も止めず、双方がサイドを取ったあとで勝ち負けを `judge.decide` で決める（p.311 の表。条件の多い側の勝ち、同じ数ならサドン・デス。同じ読み S。[v0.245](both-win-v0.245.md)）。止めるのは同じきぜつの判定でほかの効果がはたらく場合と、答えていない選択がある段階。v0.247 から、ほかの効果が学習装置 1 件だけなら止めず、学習装置の決定のあと同じきぜつの処理で扱う（[v0.247](exp-all-both-ko-v0.247.md)）。v0.248 から、同じ持ち主の学習装置だけなら何件でも止めず、持ち主が選ぶ順に 1 つずつ答えたあと同じきぜつの処理で扱う（[v0.248](multi-exp-all-v0.248.md)） |
| 1 つのワザで、2 つ以上の「はんげき」がはたらくときに与える順番（v0.10） | 対応カードに、相手の複数のポケモンにダメージを与えるワザがないので起こらない（決めていない。起こったらエンジンの不具合として `RuntimeError`。そのワザを加えるときに、宣言の前に止める処理を加える。[counterattack-v0.10.md](counterattack-v0.10.md) の C34・C35）。v0.31: やきはらうで起こるので、宣言の前に `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` で止める |
| サカキのカイリキーの「こんじょう」を使えるポケモンが、ワザのダメージで HP 以上になり、同じワザでそのポケモンに効果（特殊状態・入れ替え）を与えるとき、「おもて」で「きぜつ」しなかったポケモンがその効果を受けるか（v0.11。こんじょうはワザのあとのきぜつの判定で使う（p.309）が、HP 以上になったポケモンにはあとの効果を与えない（v0.4d。p.89）） | ワザの宣言・こんらんのコインの前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT`）で拒否（ダメージの候補のどれかで HP 以上になりうるとき。状態・乱数・ログは変わらない）。使えない（ねむり・マヒ・こんらん・かがくへんかガス）・HP 以上にならないなら止めない。test_guts_v0_11.py `G37Test`・test_unresolved_boundaries_v0_4e.py `KoPreventionAttackEffectTest`（[guts-v0.11.md](guts-v0.11.md) の G37・G30） |
| 同じきぜつの判定で、こんじょう（などきぜつするときに使える特殊能力）を使えるポケモンが 2 匹以上いるときの宣言の順番（v0.11） | 対応カードに、相手の複数のポケモンにダメージを与えるワザがないので起こらない（決めていない。起こったらエンジンの不具合として `RuntimeError`。そのワザ・効果（きあいのハチマキなど）を加えるときに、宣言の前に止める処理を加える。[guts-v0.11.md](guts-v0.11.md) の G40・G16）。v0.31: やきはらうで起こるので、宣言の前に `UNRESOLVED_KO_PREVENTION_ORDER` で止める |
| R団のファイヤーがワザのダメージで、ワザを使ったポケモンが「ほのおのかべ」のダメージで、そろってきぜつする（「ほのおのかべ」がなければきぜつしない）とき、2 匹が「同時に「きぜつ」した」ことになるか（v0.12。p.324 の「1つのワザや特殊能力などによって引き起こされることがら」に、前の番のワザが与えた効果のダメージが含まれるか。v0.10 の C18 と同じ問い） | ワザの宣言・こんらんのコインの前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT`）で拒否（同じコインの結果でいっしょに起こるダメージの組のどれかでその場合になりうるとき。「ほのおのかべ」のダメージで、ワザを使ったポケモンの「はんげき」が与える 10 も数える）。状態・乱数・ログは変わらない。勝者を推測で決めない。「こんじょう」で解決したことにしない。自然な対戦 100 局で 1 回、ストレス実行 400 局で 10 回起こった。test_rocket_moltres_v0_12.py `test_hurricane_punch_is_stopped`・`CoinIndependenceTest`・test_unresolved_boundaries_v0_4e.py `RetaliationDoubleKnockoutBoundaryTest`（[rocket-moltres-v0.12.md](rocket-moltres-v0.12.md) の W24） v0.13 で、わるいカメールがワザのダメージで、ワザを使ったポケモンが「こうらがえし」で返すダメージで、そろってきぜつしうる場合（S37）も同じ問いなので、同じコードで止める（新しいコードではない。返す量は組ごとに受けたダメージで計算する。[shell-attack-v0.13.md](shell-attack-v0.13.md)）。v0.246 から、同じきぜつの判定でほかの効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・学習装置・［みちづれ］）がはたらかなければ止めず、今のワザによるきぜつと返すダメージによるきぜつを同じきぜつの処理で扱う（C18 と同じ読み S。プレイ用エンジンの実装解釈。双方がサイドを取ったあとで `judge.decide` が勝ち負けを決め、決まらなければ双方がバトル場に出して続け、同じ数ならサドン・デス。[v0.246](retaliation-both-ko-v0.246.md)）。止めるのはほかの効果がはたらく場合、答えていない選択がある段階、先読みの上限を超えたあとの確かめと v0.13 の約束の実装。v0.247 から、ほかの効果が学習装置 1 件だけなら止めず、学習装置の決定のあと同じきぜつの処理で扱う（[v0.247](exp-all-both-ko-v0.247.md)）。v0.248 から、同じ持ち主の学習装置だけなら何件でも止めず、持ち主が選ぶ順に 1 つずつ答えたあと同じきぜつの処理で扱う（[v0.248](multi-exp-all-v0.248.md)） |
| かがくへんかガスを持つポケモンと R団のファイヤーが同じきぜつの判定できぜつするとき、「ふしちょう」を使えるか（v0.12。ガスがきぜつの時点ではたらいているか、手札に加える時点で消えているか） | 対応カードでは起こらない（W24・`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT` が先に止める。決めていない。起こったらエンジンの不具合として `RuntimeError`。[phoenix-v0.12.md](phoenix-v0.12.md) の P19）。v0.31: やきはらうで起こるので、宣言の前に `UNRESOLVED_PHOENIX_GAS_SOURCE_KNOCKOUT` で止める |
| 同じきぜつで、きぜつしたときに使える特殊能力（「ふしちょう」）の候補が 2 つ以上あるときの順番（v0.12） | 対応カードでは起こらない（R団のファイヤーが 2 匹同時にきぜつする場合は先に止めている。決めていない。起こったらエンジンの不具合として `RuntimeError`。[phoenix-v0.12.md](phoenix-v0.12.md) の P32）。v0.31: やきはらうで起こるので、宣言の前に `UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER` で止める |
| 「ダメージを受けない」状態（「かたまる」）のポケモンに、コインでダメージの量を決める要素だけのワザ（ドードーの「みだれづき」）を使うとき、無効になる要素のコインを投げるか（v0.4b） | ワザの宣言・こんらんのコインの前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_PREVENTED_COIN_DAMAGE`）で拒否。状態も乱数も変わらない。自然な対戦 40 局で 13 回起こった。v0.4c のスピアーの「ダブルニードル」（同じ `CoinFlipDamage`）にも同じく当てはまる（v0.4c の自然な対戦 40 局で 5 回）。通常の相手には使える。test_harden_v0_4b.py `test_coin_damage_against_prevention_is_unresolved`・test_stage2_v0_4c.py `PreventedTargetTest`・test_effect_preflight_v0_3d.py `CoinIndependenceTest`（[persistent-damage-v0.4b.md](persistent-damage-v0.4b.md) 5 章）。v0.201 から、「コインを投げて「おもて」なら、N ダメージを追加する」ワザ（HeadsBonus）は、ダメージだけを無効にする効果の相手にはコインを投げて無効を当てる（実装解釈。[v0.201](quick-attack-prevented-coin-v0.201.md)）。v0.202 から、この行の「みだれづき」「ダブルニードル」を含む「おもて」の数×のワザ（CoinFlipDamage・HeadsTimes）も同じ（実装解釈。テストは test_harden_v0_4b.py `test_coin_damage_against_prevention_flips_and_prevents`・test_stage2_v0_4c.py `PreventedTargetTest`・test_coin_times_prevented_damage_v0_202.py。[v0.202](coin-times-prevented-damage-v0.202.md)）。バリアーの相手・たまなげMAX・いかりのスーパーパンチなどは止まるまま。v0.205 から、バリアー（ワザを受けない）の相手にも、ワザが相手へのダメージだけで終わるなら、コインを投げてバリアーがダメージを無効にする（[v0.205](barrier-coin-damage-v0.205.md)） |
| 「わるいねぞう」（特殊能力によるダメージ）の 20 に弱点・抵抗力を計算するか（v0.17b。Z9） | 計算するかで結果が変わる場合（受けるポケモンの弱点・抵抗力が与えるポケモンのタイプ）だけ止める（問い `power_damage_weakness_resistance`。R団のカビゴンは無色で、無色の弱点・抵抗力を持つカードはないので起こらない）。v0.61 で［ファイナルビーム］（弱点「水」のポケモンが受ける）で起こるようになり、停止コード `UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE` を付けた（使うを選ぶと止める）。v0.241 からマチスのマルマインの［ショックボム］の 20 は弱点・抵抗力を計算しない（実装解釈。[v0.241](shock-blast-fixed-damage-v0.241.md)）ので、この問いで止めない。v0.242 から［ファイナルビーム］・［わんぱくパンチ］・［わるいねぞう］も計算しない（[v0.242](power-damage-weakness-resistance-v0.242.md)）。今もこの停止コードで止めるのは、［わんぱくパンチ］の相手のバトル場がうらのカードのとき（別の論点）だけ。test_rocket_snorlax_v0_17b.py `test_weakness_resistance_guard`・test_reactive_powers_trainer_damage_v0_61.py・test_shock_blast_fixed_damage_v0_241.py・test_power_damage_weakness_resistance_v0_242.py |
| 「ダメージを与えた後、…」の効果（たおれこむ・v0.18c からナツメのヤドンのぐうたらこうげき）で、そのダメージの要素がダメージを与えなかったときに効果を与えるか（v0.17b。Z23。v0.18b で場合を Z23-a 要素が無効・Z23-b 計算の結果が 0（ディフェンダー・抵抗力）・Z23-c「とうめい」・Z23-d 対象がいない（起こらない）に分けた） | ワザの宣言の前に `UseAttack` を `UnsupportedError`（`UNRESOLVED_EFFECT_AFTER_NO_DAMAGE`。理由の文が場合を書く）。test_rocket_snorlax_v0_17b.py `test_no_damage_stops_before_the_attack`、test_unresolved_boundaries_v0_4e.py `EffectAfterNoDamageBoundaryTest`、test_unresolved_research_v0_18b.py `EffectAfterNoDamageSubcaseTest`・`TargetGoneIsUnreachableTest`、test_sabrinas_slowpoke_v0_18c.py `NoDamageStopTest` |
| キョウのベトベトンの「だつりょくえき」が宣言する特殊能力か・処理する時点・ダメージを与えたポケモンがすでに HP 以上のとき・エネルギーカードがないとき・ほかの効果と重なるとき（v0.17c。DR1・DR6・DR8・DR13・DR18） | v0.68 から、DR1・DR6 は採用の仕様で処理する（自動的にはたらく・ダメージのあと追加の効果の前。裁定としては UNRESOLVED のまま）。DR8 は `UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT`・DR13 は `UNRESOLVED_ENERGY_DRAIN_NO_ENERGY`・DR18 は `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` で止める（[final-pmcg-cards-v0.68.md](final-pmcg-cards-v0.68.md) 3 章）。v0.67 までは、カードを未対応にしたまま（実装を延期。エンジンの止める処理はない）。v0.18b で調べ直し、DR1・DR6 は UNRESOLVED のまま。v0.18d の結論も DEFER。[kogas-muk-event-design-v0.17c.md](kogas-muk-event-design-v0.17c.md)・[unresolved-research-v0.18b.md](unresolved-research-v0.18b.md)・[mid-window-decisions-v0.18d.md](mid-window-decisions-v0.18d.md) |
| 「みちづれ」で相手の対戦ポケモンも「きぜつ」するとき、同時のきぜつか（v0.31。HC2） | 勝ち負けが決まる場合（サイドを取りきる・場にポケモンがいなくなる）だけ、相手のワザの宣言の前に `UNRESOLVED_DESTINY_BOND_KNOCKOUT` で止める。決まらなければ両方がサイドを取る。v0.239 から、双方のきぜつとサイドを反映して勝ちの条件を満たすのが片方のプレイヤーだけなら止めず、同時のきぜつとして処理する（[調査](destiny-bond-hc2-v0.238.md)の読み S。プレイ用のエンジンの実装解釈。両方がサイドを取るので番のプレイヤーが順番を選び、負ける側もサイドを取る。[v0.239](destiny-bond-one-side-win-v0.239.md)）。v0.245 から、双方が満たす場合も止めず、ワザのきぜつと［みちづれ］のきぜつを同時のきぜつとして双方がサイドを取ったあとで、勝ち負けを `judge.decide` で決める（条件の多い側の勝ち、同じ数ならサドン・デス。プレイ用のエンジンの実装解釈。発動の条件と期間はそのまま。[v0.245](both-win-v0.245.md)）。この問いの記録 `destiny_bond_knockout` は投げられなくなり、止めるのはきぜつを防ぐ効果と重なる場合（`destiny_bond_with_ko_prevention`）だけ |
| 「ワザをうけない」状態（バリアー）のポケモンへの効果だけを決めるコインを投げるか（v0.31。HC3） | 宣言の前に `UNRESOLVED_PREVENTED_EFFECT_COIN` で止める。v0.34 から、要素の並びのコインが決める要素がどれも相手の対戦ポケモンへの要素で、効果を含み、どれも無効なとき（ねばりつく・じごくがため・からではさむ・くさいガス）も同じ（[barrier-resume-coin-bonus-v0.34.md](barrier-resume-coin-bonus-v0.34.md) 2 章）。v0.204 から、ダメージのあとに相手の特殊状態を決めるコイン（ほかの要素が相手へのダメージだけのワザ）は、コインを投げてバリアーが無効にする（実装解釈。[v0.204](barrier-effect-coin-v0.204.md)）。v0.206 から、ダメージのない効果のコインだけのワザ（なめるなど）も同じ（[v0.206](barrier-effect-only-coin-v0.206.md)）。v0.207 から、「おもて」と「うら」で効果の違うコイン（くさいガスなど）も同じ（[v0.207](barrier-either-status-coin-v0.207.md)）。v0.208 から、条件のない決まった量の自分へのダメージのあるワザ（どくばりタックル）も同じで、自分へのダメージは与える（[v0.208](barrier-self-damage-coin-v0.208.md)）。v0.209 から、条件のない決まった枚数の自分のエネルギーのトラッシュのあるワザ（ふしぎなほのお）も同じで、トラッシュは行う（[v0.209](barrier-own-energy-discard-coin-v0.209.md)）。v0.210 から、自分のマーカーを取りのぞくワザ（ほねこんぼう）も同じで、取りのぞきは行う（[v0.210](barrier-bone-club-coin-v0.210.md)）。v0.211 から、特別などくのコインと、ワザ全体のコインが相手へのダメージと特殊状態だけを決めるワザも同じ（19 の登録。成否のコインと［ベトベトハンド］は HC3 のまま。[v0.211](barrier-remaining-hc3-v0.211.md)）。v0.212 から、「おもて」の数 × 20 のダメージのあとに「おもて」の数で特殊状態を決めるワザ（クロスアタック・サンダーニードル）も同じ（[v0.212](barrier-coin-count-status-v0.212.md)）。v0.213 から、移動を禁止するコインのワザ（どくしばり・しめつづける・とりかこむ・からまるいと・からみつく・クモのす）も同じ。ワザの禁止（こおりつかせる・にらみつける）は HC3 のまま（[v0.213](barrier-retreat-lock-coin-v0.213.md)）。v0.214 から、コインでワザの成否を決め、成功したら相手へのダメージと特殊状態だけのワザ（からではさむ・とげでつつく・でんじほう・ヘッドプレス）も同じで、失敗の面は失敗（[v0.214](barrier-failure-coin-v0.214.md)）。v0.215 から、コインで入れ替えて新しく出たポケモンをどくにするベトベトハンドも同じで、入れ替えが防がれるので、どくにしない（[v0.215](barrier-switch-coin-v0.215.md)）。v0.216 から、コインで入れ替える残りのワザ（ほえる・ゆうわく・いかくこうげきのこの要素のコインと、ふんだりけったり・クリスタルウェーブ・すくいなげのワザ全体のコイン）も同じで、入れ替えになる面でもバリアーが入れ替えを防ぎ、決定を出さない（[v0.216](barrier-forced-switch-coin-v0.216.md)）。v0.217 から、コインでワザの禁止を決めるワザ（こおりつかせる・にらみつける・しっぽをふる・あんじをかける・かなしばり）と、ワザ全体のコインで相手への処理だけを決めるこわいかお・ねばるみつ・やみのこえ・エナジーサイクル・プレゼントも同じ。選ぶ決定が受けるかの評価の前に出るペイント・ミラクルリーフは HC3 のまま（[v0.217](barrier-attack-lock-coin-v0.217.md)）。v0.218 から、ペイント・ミラクルリーフも同じで、選ぶ色・特殊状態は効果の内容だけを決めるので、バリアーが防ぐなら選ぶ決定を出さない（ミラクルリーフのコインは守られた相手のエネルギーの数ぶん。[v0.218](barrier-chosen-effect-coin-v0.218.md)）。v0.219 から、この要素のコインで特殊状態を選ぶミラクルかふん・ミラクルりんぷん・デルタビームも同じ（[v0.219](barrier-element-coin-chosen-status-v0.219.md)）。v0.220 から、この要素のコインで次の相手の番の「にげる」・エネルギーカードをつけることを禁止するいわふうじ・ようかいえき・だきつく・クリスタルビームも同じで、「おもて」でもバリアーが禁止を防ぐ（[v0.220](barrier-element-coin-move-lock-v0.220.md)）。v0.221 から、ダメージのあとのこの要素のコインで相手の対戦ポケモンのエネルギーカードを 1 枚トラッシュするはかいビーム・はかいでんぱ・ようかい・サイコブラスト・はかいのうず・はかいのいちげきも同じで、「おもて」でもトラッシュするカードを選ぶ決定を出さずにバリアーが防ぐ。スーパーデストロイ・やきつくすは HC3 のまま（[v0.221](barrier-opponent-energy-discard-coin-v0.221.md)）。v0.222 から、この要素のコインで相手の対戦ポケモンにマーカーをのせるあくまののろい・やきこがすも同じで、「おもて」でもバリアーがマーカーを防ぐ（のせないので、のろいマーカーの ×4・くろこげマーカーのポケモンチェックのコインも起こらない。[v0.222](barrier-marker-coin-v0.222.md)）。v0.223 から、ダメージのあとのこの要素のコインで「それ以後ワザを使うときにコインを投げる」効果を与えるスミをかける・オクタンほうも同じで、「おもて」でもバリアーが効果を防ぐ（つかないので、次のワザにこの効果のコインはない。[v0.223](barrier-next-attack-coin-v0.223.md)）。v0.224 から、残る 7 登録（スーパーデストロイ・やきつくすの相手の場の全員へのエネルギーのトラッシュ、ライフダウン 2・サイキックダメージのダメージカウンター、ツイスターの手札にもどす効果、ふしぎなかおりの相手の場の回復）も同じで、守られたポケモンへの効果だけを防ぎ、防がれる効果だけの選択は出さず、守られていない控えと使ったプレイヤーの側の処理は続ける。登録のあるすべてのワザで HC3 は 0（[v0.224](barrier-last-hc3-v0.224.md)）。v0.228 から、やさしいカイリューの［ひかりのはどう］（ワザによる「ダメージ以外の効果」を受けない）の相手にも、この要素のコインで相手の対戦ポケモンの特殊状態だけを決め、ほかの処理が同じ相手への通常のダメージだけのワザ（さいあくかふんなど 151 登録）は、ダメージを与え、コインを投げ、特殊状態を防ぐ（プレイ用のエンジンの実装解釈。[v0.228](light-pulse-status-coin-v0.228.md)）。v0.229 から、ワザ全体のコインで相手の対戦ポケモンの複数の特殊状態を決め、ほかの処理が同じ相手への通常のダメージだけのワザ（ぜんしんばり・いやなかふんなど 8 登録）も同じ（[v0.229](light-pulse-multi-status-coin-v0.229.md)）。v0.230 から、コインで入れ替え・特殊状態・「にげる」の効果を決める［ベトベトハンド］・［げんかくおんぱ］・［どくしばり］・［しめつづける］・［とりかこむ］の 5 登録も、対象への効果を［ひかりのはどう］が防ぐ（[v0.230](light-pulse-whole-coin-effects-v0.230.md)）。v0.231 から、この要素のコインで相手の対戦ポケモンの移動の禁止か入れ替えだけを決める［からまるいと］・［からみつく］・［クモのす］・［いわふうじ］・［ようかいえき］・［だきつく］・［いかくこうげき］・［ゆうわく］・［ほえる］の 12 登録も、禁止・入れ替えを［ひかりのはどう］が防ぐ（[v0.231](light-pulse-move-lock-switch-coin-v0.231.md)）。v0.232 から、この要素のコインで相手の対戦ポケモンのワザの禁止かエネルギーカードをつける禁止だけを決める［しっぽをふる］・［にらみつける］・［あんじをかける］・［かなしばり］・［こおりつかせる］・［クリスタルビーム］の 15 登録も、禁止を［ひかりのはどう］が防ぐ（[v0.232](light-pulse-attack-attach-lock-coin-v0.232.md)）。v0.233 から、この要素のコインで、相手がそれ以後ワザを使うときにコインを投げさせる効果か、相手にのせるマーカーだけを決める［スミをかける］・［オクタンほう］・［あくまののろい］・［やきこがす］の 4 登録も、効果・マーカーを［ひかりのはどう］が防ぐ（[v0.233](light-pulse-attack-check-marker-coin-v0.233.md)）。v0.234 から、この要素のコインで相手のエネルギーカードのトラッシュを決める［ようかい］・［サイコブラスト］・［はかいのうず］・［はかいのいちげき］・［スーパーデストロイ］・［やきつくす］の 6 登録も、守られたポケモンのトラッシュを［ひかりのはどう］が防ぐ（[v0.234](light-pulse-opponent-energy-discard-coin-v0.234.md)）。v0.235 から、コインで選ぶ特殊状態を決める［ミラクルかふん］・［ミラクルりんぷん］・［デルタビーム］（この要素のコイン）・［ミラクルリーフ］（相手のエネルギーの数ぶんのワザ全体のコイン）の 4 登録も、選ぶ前に特殊状態を［ひかりのはどう］が防ぐ（[v0.235](light-pulse-chosen-status-coin-v0.235.md)）。v0.236 から、コインでダメージカウンターをのせる［ライフダウン］（この要素のコイン）・［サイキックダメージ］（コイン 3 枚）の 3 登録も、のせる前にダメージカウンターを［ひかりのはどう］が防ぐ（[v0.236](light-pulse-counter-coin-v0.236.md)）。v0.237 から、ワザを使ったポケモン自身への処理もある［ねころぶ］（2 登録）・［どくばりタックル］・［ふしぎなほのお］の 4 登録も、自分への処理は文面どおり行い、相手への特殊状態を［ひかりのはどう］が防ぐ（[v0.237](light-pulse-self-side-coin-v0.237.md)）。v0.238 から、残った［ツイスター］・［やみのこえ］・［エナジーサイクル］・［すくいなげ］の 4 登録も、ダメージを与え、コインを投げ、もどす効果・入れ替え・エネルギーのつけ替えを［ひかりのはどう］が防ぐ（[v0.238](light-pulse-last-hc3-v0.238.md)）。［ひかりのはどう］の相手の HC3 の登録はなくなった（［ニュートラルシールド］などは HC3 のまま） |
| 無色をふくむワザで、多い水エネルギーの数（v0.31。HC4。第4弾のコダックの「みずでっぽう」） | 読み方で数が変わるときだけ、宣言の前に `UNRESOLVED_EXTRA_ENERGY_COLORLESS` で止める |
| 「好きなだけはがしてすてる」で 0 枚を選べるか（v0.31。HC5。やまやき） | 0 枚の答えを `UNRESOLVED_DISCARD_ANY_NUMBER_ZERO` で拒否（決定は待ったまま） |
| 山札の上から決まった枚数をトラッシュする効果で山札が足りない場合（v0.31。HC6。マグマふんしゅつ・やまやき） | `UNRESOLVED_DISCARD_DECK_SHORT`（宣言の前、またはやまやきの答えのとき）。v0.256 から、集合 `CS-KYUURA-PLAY-TR9@1` を選んだ対戦では止めず、山札にあるだけをトラッシュする（続行規約 `PC-DISCARD-DECK-SHORT@1`。既定の集合は今までどおり止める。[play-convention-tr9-v0.256.md](play-convention-tr9-v0.256.md)） |
| 「最大2枚を取り出して」で 0 枚を選べるか（v0.31。HC7。たいでん。v0.46 のエリカのフシギバナの「せいちょう」の「最大2枚」も同じ問い） | 0 枚の答えを `UNRESOLVED_ATTACH_FROM_DISCARD_ZERO` で拒否。v0.227 から、マチスのエレブーの［たいでん］3 登録は雷があれば 1〜2 枚（空の答えは通常の不正な入力。プレイ用のエンジンの実装解釈。[v0.227](taiden-at-least-one-v0.227.md)）。ほかの「最大N枚」は HC7 のまま |
| ダメージカウンターがのっていないときに「しぜんになおる」を使えるか（v0.31。HC8） | `UsePokemonPower` を `UNRESOLVED_POWER_HEAL_WITHOUT_DAMAGE` で拒否 |
| 相手のワザを自分のワザとして使うとき、使うワザの条件の扱いが決められない（v0.31。HC9） | そのワザを選ぶと `UNRESOLVED_COPIED_ATTACK`。選べるワザがすべてそうなら宣言の前 |
| エナジーバーンで「炎」になった草エネルギーカードをエナジートランスでつけかえられるか（v0.31。HC10） | `UsePokemonPower` を `UNRESOLVED_ENERGY_BURN_TRANSFER` で拒否 |
| ルージュラの「ヨガのポーズ」の「相手のポケモンにのっているダメージカウンター」が、相手の対戦ポケモンか場のポケモンすべてか（v0.32。CD4。v0.33 で既存の記録を再検討したが決まらない。[cd4-opponent-energy-coins-v0.33.md](cd4-opponent-energy-coins-v0.33.md) 2 章） | 相手の控えポケモンにダメージカウンターがのっていて読み方で答えが変わるときだけ、宣言の前に `UNRESOLVED_OPPONENT_POKEMON_COUNTERS` で止める |
| どく状態（通常のどく、または受けるダメージの違う特殊などく）のポケモンを、特殊などく状態にする効果を受けたとき（v0.34。TP3。p.322 は特殊などく → 通常のどくの向きだけを書く。docs/special-conditions-v0.3a.md の 15 が、ニドキングの「どくどく」で起こるようになった） | 宣言の前に `UNRESOLVED_SPECIAL_POISON_OVERWRITE` で止める（[barrier-resume-coin-bonus-v0.34.md](barrier-resume-coin-bonus-v0.34.md) 5 章） |
| カラカラの「なきつく」の「このカードにワザを使う時」に、カラカラが控えにいるときの控えポケモンへのダメージを含むか（v0.34。NK5） | なきつくを受けたポケモンのワザが、控えにいるカラカラにダメージを与えうるとき、宣言の前に `UNRESOLVED_REDUCED_DAMAGE_BENCH_TARGET` で止める（[barrier-resume-coin-bonus-v0.34.md](barrier-resume-coin-bonus-v0.34.md) 6.2） |
| こんらん状態のポケモンが p.309 の手順 4 の効果（すなかけ・えんまくなど）を受けてワザを使うとき、手順 4 のコインで失敗したあとに手順 5 のこんらんのコインをするか（v0.36。AC6。p.309 は手順 4 で失敗したときの手順 5 を書かない） | 手順 4 のコインの前に `UNRESOLVED_ATTACK_CHECK_CONFUSION` で止める（[sand-attack-retreat-lock-v0.36.md](sand-attack-retreat-lock-v0.36.md) 2.2） |
| キョウのドガースの「くもがくれガス」で自分を山札にもどし（バトル場が空く）、同じワザで相手の対戦ポケモンが HP 以上になるとき、バトル場に出す時点ときぜつの処理の順番（v0.36。RD9） | 宣言の前に `UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT` で止める（[sand-attack-retreat-lock-v0.36.md](sand-attack-retreat-lock-v0.36.md) 4 章） |
| 説明に「弱点・抵抗力」に関係なくのない控えポケモンへのダメージ（第1弾のダグトリオの「じしん」）に、弱点・抵抗力を計算するか（v0.37。JS1。kyuura の `bench_weakness` は第2版の時期の会報・第4版の冊子の記録だけ） | 控えに、ワザを使うポケモンのタイプに弱点・抵抗力を持つポケモンがいて、読み方で受けるダメージが変わるときだけ、宣言の前に `UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE` で止める（[fifteen-reused-effects-v0.37.md](fifteen-reused-effects-v0.37.md) 4 章）。v0.39 から、第1弾のじばく（お互いの控え）・ビリビリ（同じタイプの控え）も同じ問いで、スパークは選ぶ控えごとに確かめる（選べるが選ぶと止める。どの控えでも変わるなら宣言の前。[selfdestruct-spread-count-v0.39.md](selfdestruct-spread-count-v0.39.md) 6 章） |
| 「ダメージを受けたとき」の効果（はんげき・わるいねぞう・ほのおのかべ・こうらがえし）がはたらき、ワザの要素がダメージ以外の効果をはさんでもう一度ダメージの要素を持つ（サイドンの「げきとつ」の入れ替え → 自分にも 20）とき、その効果を処理する時点（v0.38。GK1。記録の時点「ダメージの処理をすべてのせたあと、かつダメージ以外の効果の前」がこの並びにない） | 効果がはたらくときだけ、宣言の前に `UNRESOLVED_DAMAGE_TRIGGER_TIMING` で止める（[bench-switch-combined-v0.38.md](bench-switch-combined-v0.38.md) 5 章） |
| 相手の控えポケモンがいるとき、ライチュウ（化石の秘密）の「ギガスパーク」の「相手の控えポケモンから最大3匹を選び」で 0 匹を選べるか（v0.39。GS1。v0.9 の H4・v0.23 の ER9 と同じ言い回しの別のワザの問いで、それらの答えで決めない） | 0 匹の答えだけを `UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE` で止め、決定は待ったまま（1 匹以上を選び直せる。[selfdestruct-spread-count-v0.39.md](selfdestruct-spread-count-v0.39.md) 5 章） |
| サカキのニドキングの「すごむ」（「次の相手の番、このカードがバトル場にいる限り、ワザを使えない」）を受けたポケモンの持ち主が、その番にサカキのニドキングをバトル場からはなれさせたあと、同じ番にもう一度バトル場にもどした場合、効果がまたはたらくか（v0.40。SG1。「いる限り」が、はなれた時点で終わるかを記録・印刷の文面が書かない） | 突風でそのポケモンをバトル場にもどす答えだけを `UNRESOLVED_ATTACK_LOCK_SOURCE_RETURNED` で止める（選べるが選ぶと止める。それしか選べなければ突風を使う前に止める。ほかの控えを選ぶ答え・効果のないときの突風は止めない。[count-condition-switch-return-v0.40.md](count-condition-switch-return-v0.40.md) 5 章） |
| ナツメのゴルダックの「ダメージシフト」（自分の場からとりのぞいて相手にのせる）・R団のミュウツーの「チェンジダメージ」（自分と相手のカウンターを取り替える）で、相手の対戦ポケモンがその効果を受けない（「ワザをうけない」状態・「とうめい」）とき、自分の側を処理するか（v0.41。CX1。1 つの効果として全体を処理しないか、自分の側だけを処理するかを記録・印刷の文面が書かない） | 移す・取り替えるカウンターがあるときだけ、宣言の前に `UNRESOLVED_COUNTER_TRANSFER_PROTECTED` で止める（「とうめい」は先読みがコインのすべての結果を試して見つける。カウンターがない・数が同じなら止めない。[heal-counter-status-v0.41.md](heal-counter-status-v0.41.md) 5 章） |
| エリカのウツボットの［かおりのわな］を、相手に控えポケモンがいないときに使えるか（コインを投げ、使ったことになるか）（v0.42。PW1。説明に「控えがいないときは使えない」の記述がなく、v0.21 の突風の GW5 とは別のカードの問い。kyuura の記録にない） | 宣言の前（コインの前）に `UNRESOLVED_POWER_SWITCH_WITHOUT_OPPONENT_BENCH` で `UsePokemonPower` を拒否（[power-decisions-v0.42.md](power-decisions-v0.42.md) 6 章） |
| わるいユンゲラーの［ぶっしつこうかん］を、手札が 0 枚のときに使えるか（トラッシュしないで山札から引くか）（v0.42。PW2。説明はパソコン通信・エネルギー回収の「トラッシュしなければ、このカードは使えない」の形ではない。kyuura の記録にない） | 宣言の前に `UNRESOLVED_POWER_DISCARD_WITHOUT_HAND` で `UsePokemonPower` を拒否（[power-decisions-v0.42.md](power-decisions-v0.42.md) 6 章） |
| 特殊能力の説明の「最大N枚」「1枚選び出し」で、選ぶカードが 0 枚になるとき、その特殊能力を使えるか（使ったことになるか・そのあと山札を切るか）（v0.43。PW3。エリカのマダツボミの［ようぶんきゅうしゅう］・わるいハクリューの［しんかのひかり］・わるいカイリューの［てしたをよぶ］で共通の 1 つの問い。kyuura の記録にない） | ようぶんきゅうしゅうは選べるカードがなければ宣言の前・0 枚の答えは決定を待ったまま、しんかのひかりは山札に進化カードがなければ宣言の前、てしたをよぶはベンチに空きがない・山札にたねポケモンがないなら使う機会で使うを選ぶと止める（使わないは選べる）・0 枚の答えは決定を待ったまま、どれも `UNRESOLVED_POWER_ZERO_CARDS`（[declared-entry-powers-v0.43.md](declared-entry-powers-v0.43.md) 6 章） |
| ワザの効果で山札から進化カードを重ねた（エリカのピッピの「つきのちから」）とき、そのカードの「場に出た時」に使える特殊能力（わるいカイリューの［てしたをよぶ］）を使えるか（v0.43。PW4。p.309 の「ワザを使っている最中に…特殊能力の使用を宣言してはいけません」と、場に出た時に 1 度だけ使える説明。kyuura の記録にない） | 山札の進化カードを選ぶ決定で、そのカードは選べるが選ぶと `UNRESOLVED_ENTRY_POWER_DURING_ATTACK`。重ねられるカードがどれもそうなら、ワザの宣言の前に止める（[declared-entry-powers-v0.43.md](declared-entry-powers-v0.43.md) 6 章） |
| 説明が決まった枚数（「カードを2枚選び」「もどしたのと同じ枚数」）のカードを選ばせるとき、選べるカードがその枚数より少ない場合に、選べるだけ選ぶのか、その内容を処理しないのか（v0.44。FC1。_____のラッキーの「ラッキーたまご」・ナツメのバリヤードの「てじな」で共通の 1 つの問い。p.309 は対象がないときの規定で、足りないときを書かない。kyuura の記録にない） | ラッキーたまごは手札が 2 枚より少ないときワザの宣言の前（「うら」がありうる）、てじなはもどす枚数より山札の基本エネルギーカード（もどしたカードを含む）が少なく 1 枚以上のとき段階 1 の答え（決定は待ったまま）、どれも `UNRESOLVED_STATED_CARDS_SHORT`（[search-evolution-once-attacks-v0.44.md](search-evolution-once-attacks-v0.44.md) 7 章） |
| 自分の場に「サカキのポケモン」がいないときにトレーナーのサカキを使えるか（v0.44。TR1。kyuura の記録にない） | 使う前に `UNRESOLVED_TRAINER_WITHOUT_TARGET` （[search-evolution-once-attacks-v0.44.md](search-evolution-once-attacks-v0.44.md) 7 章） |
| サカキの許可のあるポケモン（今の番に場に出した・進化した）を、山札から重ねる効果（ワザ・特殊能力）で進化させられるか（v0.44。GV1。説明の「(ポケモンを進化させる時には、あなたの手札から「進化カード」を出して…)」が許可を手札から重ねる進化に限るのか。kyuura に論点がない） | v0.44 はコードのない問い（今の対応カードでは起こらないとした）。エリカのピッピの「つきのちから」で、この番に場に出して許可を受けたサカキのコイキングにサカキのギャラドスを重ねられる場面で起こり、内部エラーになっていたので、v0.45 から宣言の前（コインの前）に `UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK`（[conditional-damage-energy-v0.45.md](conditional-damage-energy-v0.45.md) 2 章） |
| p.309 の手順 4 の効果（すなかけ・えんまく・スミをかけるなど）を 2 つ以上受けたポケモンがワザを使うとき、効果ごとにコインを投げるのか（その順番）、1 枚のコインで両方を決めるのか（v0.36 の AC13。p.309・p.322・p.323 から決められない。kyuura の記録にない） | v0.36〜v0.44 は対応カードで起こらず RuntimeError。v0.45 のスミをかけるの期限のない効果で起こるので、宣言のあと・手順 4 のコインの前に `UNRESOLVED_MULTIPLE_ATTACK_CHECKS`（こんらんの AC6 より先。[conditional-damage-energy-v0.45.md](conditional-damage-energy-v0.45.md) 5 章） |
| エリカのフシギソウの［くつろぐかおり］（「ワザが使われた時、すでに…」）を、返す効果のダメージ（ほのおのかべ・こうらがえし・クロスカウンター。ワザによるダメージ）に当てはめるか（「ワザが使われた時」が返す効果を与えた前の番のワザか、きっかけのこの番のワザか）（v0.46。CP1。kyuura の記録にない） | バトル場に［くつろぐかおり］があり、当てはめるかどうかで返すダメージ（または順番の決定の要否）が変わるとき、ワザの宣言の前（コインの前）に `UNRESOLVED_CALMING_AROMA_RETALIATION`（[continuous-powers-v0.46.md](continuous-powers-v0.46.md) 4.3 節・5 章） |
| 「にげる」のエネルギーを少なくする特殊能力（ドードリオの［にげるサポート］）と増やす特殊能力（わるいベトベトンの［ねんちゃくえき］）が両方はたらき、少なくする数が印刷の数より多いとき、先に少なくして 0 で止めてから増やすのか、合わせてから 0 で止めるのか（v0.46。CP2。kyuura の記録にない） | 2 つの読み方でトラッシュしてよいかが変わる数の「にげる」を、エネルギーのトラッシュ・こんらんのコインの前に `UNRESOLVED_RETREAT_COST_FLOOR`（どちらの読み方でも足りる数は受け付ける。[continuous-powers-v0.46.md](continuous-powers-v0.46.md) 4.5 節・5 章） |
| 対戦準備で、手札にたねポケモンがなく、なにかの化石・ピッピ人形（場に出ているとき以外はトレーナーカード）があるときに切り直すのか、それを最初のポケモンとして出せるのか（v0.47。PF1。p.308 とカードの文面で決まらない。1997 年の会報の記録は別の版。kyuura の記録にない） | 切り直しの前に `Phase.HALTED`（`UNRESOLVED_PLAY_AS_POKEMON_SETUP`）。手札にたねポケモンもあれば対戦準備は続き、これらを最初のポケモンとして出す操作だけを `UnsupportedError`（同じコード）で拒否（[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 3 章） |
| 場のなにかの化石・ピッピ人形が「にげる」ことができるか（にげるエネルギーの数）（v0.47。PF2。印刷の文面・kyuura のデータに記述がなく、pcg-search.com の「にげる -」はにげるエネルギー 0 と同じ表示。kyuura の記録にない） | バトル場のこれらの「にげる」を、エネルギーのトラッシュ・こんらんのコインの前に `UNRESOLVED_PLAY_AS_POKEMON_RETREAT`（ポケモンいれかえ・突風・ワザの入れ替えは使える。[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 3 章） |
| ポケモン育て屋さんで、場のなにかの化石（ポケモンとしてあつかわれるが、印刷のたねポケモンではない）に 1 進化を飛ばして 2 進化カード（オムスター・カブトプス）を重ねられるか（v0.47。PF3。kyuura の記録にない） | 組がそれだけなら使う前、ほかに組があればなにかの化石を選ぶ答えを `UNRESOLVED_BREEDER_ON_PLAY_AS_POKEMON`（[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 3 章） |
| カブトの［カブトアーマー］（「このカードが受けるダメージは半分(切りすて)になる。(ダメージ以外の効果はそのまま)」）を、ポケモンチェックの「どく」のダメージ（ワザによるダメージではない）に当てはめるか（v0.47。KA1。kyuura の記録にない） | 当てはめると量が変わる（どく 10 → 0・特殊などく 20 → 10）とき、どくのダメージを与える前に `Phase.HALTED`（`UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER`。[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 4.2 節） |
| モルフォンの［へんしょく］で変えた色が、使った番のあと・バトル場からベンチにもどったあと・この力が消えている（ねむり・マヒ・こんらん・かがくへんかガス）あいだも続くか（v0.48。VS1。印刷の文面は期限を書かない。持続する効果の規定はワザの効果のもの。kyuura の記録にない） | 決まらないあいだは 2 つの読み方（変えた色・印刷の色）を持ち、読み方で結果が変わる処理だけを `UNRESOLVED_SHIFT_COLOR_DURATION` で止める（ワザは宣言の前、特殊能力はカードを動かす前。[effective-pokemon-properties-v0.48.md](effective-pokemon-properties-v0.48.md) 4 章） |
| 弱点（抵抗力）を持たないポケモンの弱点（抵抗力）を、ポリゴンの「テクスチャー1」「テクスチャー2」で「好きな色にかえる」とき、新しく持たせるのか（v0.48。PG1。英語版の「If … has a Weakness」は持ち込まない。kyuura の記録にない） | ワザの宣言の前に `UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE`（弱点・抵抗力のあるポケモンには止めない。[effective-pokemon-properties-v0.48.md](effective-pokemon-properties-v0.48.md) 3.3 節） |
| ダメージ以外の原因（超のエネルギーカードが減る・［ガスのからだ］がかがくへんかガスで消える・「きょだいか」の効果が消える）で最大HPがのっているダメージ以下に下がるとき、きぜつするか・いつ判定するか（v0.48。MH1。ワザのあとのきぜつの判定のほかに記録がない。進化の H1 は広げない。kyuura の記録にない） | その操作を受け付けない（`UNRESOLVED_MAX_HP_DROP`。にげる・ポケモンいれかえ・突風・かおりのわなはコインの前・手札から出す前、ポケモンチェックの回復はコインの前に `Phase.HALTED`）。ワザの中で下がったポケモンはワザのあとのきぜつの判定できぜつ（[effective-pokemon-properties-v0.48.md](effective-pokemon-properties-v0.48.md) 5 章） |
| ［へんしん］のメタモンのワザの説明がタイプのエネルギーの数を数える・タイプのエネルギーカードを選ぶとき、どの色としても使えるエネルギーカードをそのタイプとして数えるか（v0.49。TE1。kyuura の記録にない） | 2 つの読み方（今のタイプ・すべてそのタイプ）で数・選べるカードが変わるときだけ、ワザの宣言の前に `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 5 章） |
| ［へんしん］で相手と同じカードになったメタモンが、そのカードの特殊能力を持つか（使える・はたらくか）（v0.49。TF1。英語版の「always has this Pokémon Power」は持ち込まない。kyuura の記録にない） | 常にはたらく・自動的にはたらく・きぜつするとき・きぜつしたときの特殊能力を持つ相手と同じカードになる状態を作るコマンドを受け付けない（決定の答えでどの答えでもそうなるなら `Phase.HALTED`）。宣言する特殊能力なら、写した特殊能力の使用を `UNRESOLVED_TRANSFORM_COPIED_POWER`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 5 章・7.1 節） |
| 相手の対戦ポケモンが「ばける」でほかのポケモンとしてあつかわれている・ポケモンとして出したなにかの化石・ピッピ人形のとき、［へんしん］のメタモンがどのカードと同じになるか（v0.49。TF2。kyuura の記録にない） | その状態を作るコマンドを `UNRESOLVED_TRANSFORM_MODIFIED_DEFENDER` で受け付けない（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 5 章） |
| 「ばける」でのせたカードのあるポケモンの「ばける」がかがくへんかガスで消えたとき、のせたカードのポケモンのままか（v0.49。DG1。kyuura の記録にない） | その状態を作るコマンドを `UNRESOLVED_SHAPESHIFT_SUPPRESSED` で受け付けない（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 4 章） |
| 「場に出た時」の特殊能力を持つカードを「ばける」でのせたとき、その特殊能力を使えるか（v0.49。DG2。p.69 の解説の記録は「手札から場に出したとき」の能力だけ。kyuura の記録にない） | 選べるが選ぶと `UNRESOLVED_SHAPESHIFT_ENTRY_POWER`（どれもそうなら宣言の前。[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 4 章） |
| のせたカードのあるポケモンがもう一度「ばける」を使えるか（のせたカードはどうなるか）（v0.49。DG3。kyuura の記録にない） | 宣言の前に `UNRESOLVED_SHAPESHIFT_AGAIN`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 4 章） |
| 場に出てから 1 度だけ使えるワザを、ほかのカードのワザとして（［サイコリンク］・［へんしん］・思い出させるで）使うとき、使ったことの記録をどのカードに付けるか（v0.49。VA1。kyuura の記録にない） | ワザの宣言の前に `UNRESOLVED_VIRTUAL_ONCE_ATTACK`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 7.5 節） |
| 対戦ポケモンが進化していない（進化前のカードにワザがない）ときに思い出させるを使えるか（効果のないトレーナーを使えるか）（v0.49。RC1。kyuura の記録にない） | 使う前に `UNRESOLVED_RECALL_WITHOUT_PRE_EVOLUTION_ATTACK`（カードは手札のまま。[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 6 章） |
| 思い出させるの「進化前に持っていたワザ」に、2 進化ポケモンのいちばん下のたねポケモンのワザが入るか（v0.49。RC2。英語版の「its Basic Pokémon card or any Evolution card」は持ち込まない。kyuura の記録にない） | そのワザを選ぶと `UNRESOLVED_RECALL_EARLIER_STAGE`（すぐ下のカードのワザは使える。[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 6 章） |
| 思い出させるを使ったあと対戦ポケモンが入れかわった・進化したとき、「この番だけ」の効果が使ったときの対戦ポケモンにだけ当てはまるか（v0.49。RC3。kyuura の記録にない） | 進化前のワザを選ぶと `UNRESOLVED_RECALL_TARGET_CHANGED`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 6 章） |
| 「ばける」でほかのポケモンとしてあつかわれている対戦ポケモンの「進化前」がどのカードか（v0.49。RC4。kyuura の記録にない） | 使う前、使ったあとにばけたなら進化前のワザを選ぶと `UNRESOLVED_RECALL_FORM`（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 6 章） |
| 退化スプレーで 2 枚以上はがすとき、途中の重なりで HP がのっているダメージ以下になり、はがし終えた重なりではきぜつしない（またはカウントのされ方が違う）場合、きぜつの判定をはがすたびにするか、はがし終えてからするか（v0.50。DV1。kyuura の記録にない） | はがす枚数の決定で、その枚数を選ぶと `UNRESOLVED_DEVOLUTION_INTERMEDIATE_KNOCKOUT`（[mew-devolution-spray-v0.50.md](mew-devolution-spray-v0.50.md) 6 章） |
| 今の番に退化したポケモンを、同じ番に進化させられるか（v0.50。DV2。kyuura の記録にない） | 手札からの進化・ポケモン育て屋さん・山札から重ねるワザ・［うか］で `UNRESOLVED_EVOLVE_AFTER_DEVOLUTION`（サカキの許可があっても） |
| 今の番に退化してまたいちばん上になったカードの「自分の番ごとに1回」の特殊能力を、そのカードでこの番に使っていたとき、もう一度使えるか（v0.50。DV3。kyuura の記録にない） | 特殊能力の宣言の前に `UNRESOLVED_POWER_REUSE_AFTER_DEVOLUTION` |
| 自分の場に進化ポケモンがいないとき、退化スプレーを使えるか（v0.50。DV4。kyuura の記録にない） | 使う前に `UNRESOLVED_DEVOLUTION_SPRAY_WITHOUT_TARGET` |
| 「ばける」でのせたカードのあるポケモン（「進化・退化」はできない）を退化させる効果で選べるか、選んだら何が起こるか（v0.50。DV5。kyuura の記録にない） | 選べるが選ぶと `UNRESOLVED_DEVOLUTION_TARGET_DISGUISED`。どれもそうなら、たいかビームは宣言の前・退化スプレーは使う前 |
| 自分のトラッシュにたねポケモンのカードがない・自分のベンチに空きがないとき、元気のかけらを使えるか（v0.51。RV1。印刷の文面に出せないときの記述がない。kyuura の記録にない。のちの版の「…このカードは使えない」・英語版の文面で補わない） | 使う前に `UNRESOLVED_REVIVE_WITHOUT_TARGET` |
| 相手のトラッシュにたねポケモンのカードがない・相手のベンチに空きがないとき、ポケモンの笛を使えるか（v0.51。FT1。RV1 とは別のカードの問い。kyuura の記録にない） | 使う前に `UNRESOLVED_POKEMON_FLUTE_WITHOUT_TARGET` |
| 自分に控えポケモンがいないとき、フジろうじんを使えるか（v0.52。FJ1。印刷の文面に選べないときの記述がない。kyuura の記録にない。ほかのカードの「対象がない」ときの問いの答えを流用しない） | 使う前に `UNRESOLVED_MR_FUJI_WITHOUT_BENCH` |
| ポケモン回収で手札にもどすポケモンについているトレーナーカード（プラスパワー・ディフェンダー）の行き先（v0.52。SU1。日本語の文面にない。英語版の「all cards attached」で補わない） | 選べるが選ぶと止める（どのポケモンもそうなら使う前）`UNRESOLVED_SCOOP_UP_ATTACHED_TRAINER` |
| 控えポケモンがいないとき、バトル場のポケモンをポケモン回収で手札にもどせるか（v0.52。SU2。文面の「ベンチからポケモンをバトル場にだす」をしたがえない） | 選べるが選ぶと止める（どのポケモンもそうなら使う前）`UNRESOLVED_SCOOP_UP_LAST_POKEMON` |
| 説明が山札・トラッシュから決まったカードを 1 枚選ばせる（「てよい」「ことができる」がない）トレーナー（エネルギー転送・ボスのやりかた・タケシの育て方・リサイクル）で、選べるカードがないとき使えるか（v0.53。ST1。ほかのカードの「対象がない」ときの問いの答えを流用しない） | 使う前（リサイクルはコインの前）に `UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET` |
| 夜の廃品回収の「最大3枚選び」が 0 枚を含むか（v0.53。NG1。エネルギー回収の ER9・ギガスパークの GS1 の答えを流用しない） | 0 枚の答え（決定は待ったまま）・選べるカードがないときは使う前に `UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE` |
| メンテナンスで、このカードを除く手札が 2 枚より少ないとき（v0.53。v0.44 のラッキーたまごと同じ問い FC1。印刷の文面に「使えない」はない） | 使う前に `UNRESOLVED_STATED_CARDS_SHORT`。v0.257 から、集合 `CS-KYUURA-PLAY-TR10@1` を選んだ対戦では止めず、あるだけを選ぶ（続行規約 `PC-STATED-CARDS-SHORT@1`。既定の集合は今までどおり止める。[play-convention-tr10-v0.257.md](play-convention-tr10-v0.257.md)） |
| カツラのギャンブルの「好きなだけカードを選んでトラッシュする」（「のぞむなら」がない）で 0 枚を選べるか（v0.54。v0.31 の HC5 と同じ言い回しの問い。スパイ作戦は「のぞむなら」があるので 0 枚を受け付ける） | 0 枚の答え（決定は待ったまま）・手札がこのカードだけのときは使う前に `UNRESOLVED_DISCARD_ANY_NUMBER_ZERO` |
| カスミのいかりで、山札が 7 枚より少ないとき（v0.55。MW1。「カードを引く」の「引けるだけ」を見る処理に当てはめない） | 使う前に `UNRESOLVED_MISTYS_WRATH_SHORT_DECK` |
| エネルギー・リムーブで、相手の場にエネルギーカードがないとき使えるか（v0.55。EM1） | 使う前に `UNRESOLVED_ENERGY_REMOVAL_WITHOUT_TARGET` |
| いいきずぐすりで、ダメージカウンターののっていないポケモンを対象に選べるか（v0.55。SP1。きずぐすりの問いとは別のカードの問い） | 選ぶと止める（どれもそうなら使う前）`UNRESOLVED_SUPER_POTION_UNDAMAGED_TARGET` |
| なんでもなおしの「特殊状態にあるポケモン」の範囲と、特殊状態のポケモンがいないとき使えるか（v0.55。FH1。英語版の「Your Active Pokémon」を持ち込まない） | 特殊状態のポケモンが自分の対戦ポケモンだけなら回復、ほかは使う前に `UNRESOLVED_FULL_HEAL_SCOPE` |
| サカキの切り札で、「サカキのポケモン」がいないとき（GL1）・ダメージカウンターののっていない「サカキのポケモン」を選べるか（GL2）（v0.55） | 使う前に `UNRESOLVED_LAST_RESORT_WITHOUT_TARGET`・選ぶと止める（どれもそうなら使う前）`UNRESOLVED_LAST_RESORT_UNDAMAGED_TARGET` |
| ナツメで、「ナツメのポケモン」が 2 匹いないとき（SB1）・エネルギーカードのない「ナツメのポケモン」をはがすポケモンに選べるか（SB2）（v0.55） | 使う前に `UNRESOLVED_SABRINA_WITHOUT_TWO_POKEMON`・選ぶと止める（どれもそうなら使う前）`UNRESOLVED_SABRINA_SOURCE_WITHOUT_ENERGY` |
| 超エネルギーリムーブの「相手の場のポケモン1匹から2枚」で、2 枚より少ないポケモン（v0.55。v0.44 の FC1 と同じ問い。のちの版の「2 枚まで」を持ち込まない） | 選ぶと止める（どれもそうなら使う前）`UNRESOLVED_STATED_CARDS_SHORT`。v0.257 から、集合 `CS-KYUURA-PLAY-TR10@1` を選んだ対戦では止めず、あるだけを選ぶ（続行規約 `PC-STATED-CARDS-SHORT@1`。既定の集合は今までどおり止める。[play-convention-tr10-v0.257.md](play-convention-tr10-v0.257.md)） |
| ワープポイントで、使ったプレイヤーに控えがいないとき、相手が「すごむ」の効果を与えたポケモンをバトル場にもどす（v0.55。v0.40 の SG1 と同じ問い） | 選ぶと止める（どれもそうなら使う前）`UNRESOLVED_ATTACK_LOCK_SOURCE_RETURNED` |
| マチスを、手札に「たねポケモン」がないときに使えるか（v0.56。LS1。バトル場が空いたまま番が続く状態を作らない） | 使う前に `UNRESOLVED_LT_SURGE_WITHOUT_BASIC` |
| ロケット団のワナの「最大3枚」が 0 枚を含むか（v0.56。RT1。夜の廃品回収の NG1・ギガスパークの GS1 を流用しない） | 0 個の答えは止める（決定は待ったまま）。相手の手札 0 枚ならコインの前に `UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE` |
| ロケット団員を、相手に控えポケモンがいないときに使えるか（v0.56。RG1。突風の GW5 を流用しない） | コインの前に `UNRESOLVED_ROCKET_GRUNT_WITHOUT_BENCH` |
| カスミのわがままを、このカードのほかに手札がないときに使えるか（v0.56。MY1） | 使う前に `UNRESOLVED_MISTYS_WISH_WITHOUT_HAND` |
| カスミの + 20 を、ワザを使うポケモン自身へのダメージ（「自分にも」）に当てはめるか（v0.56。MS1） | 当てはめるかで最終ダメージが変わるとき、宣言の前に `UNRESOLVED_MISTY_SELF_DAMAGE` |
| キョウのどくと、同じワザで受けるダメージの違う特殊などくの順番（v0.56。KG1。v0.3a の 15（TP3）とは別の問い） | 宣言の前に `UNRESOLVED_KOGA_POISON_ORDER` |
| トレーナーカードの使用の禁止がはたらいているプレイヤーが、場のスタジアムの効果（タマムシ・セキチク・ヤマブキ）を使えるか（v0.57。STB1） | ほかの確認のあと・状態を変える前に `UNRESOLVED_STADIUM_ACTIVATION_UNDER_TRAINER_BAN` |
| タマムシシティジムを、特殊状態のないポケモンに使えるか（v0.57。TG1） | トラッシュの前に `UNRESOLVED_CELADON_GYM_WITHOUT_CONDITION` |
| セキチクシティジムをこの番に使ったあと、別のセキチクシティジムのカードに入れかわってもう一度使えるか（v0.57。FG1） | コインの前に `UNRESOLVED_FUCHSIA_GYM_AFTER_REPLACEMENT` |
| セキチクシティジムを、自分の場に「キョウのポケモン」がいないときに使えるか（v0.57。FG2） | コインの前に `UNRESOLVED_FUCHSIA_GYM_WITHOUT_TARGET` |
| ロケット団の爆発ジムの 20 ダメージに、受けるダメージ全体を書く特殊能力（［カブトアーマー］）を当てはめるか（v0.57。EX1。v0.47 の KA1 とは別の問い） | 量が変わるとき、コインの前に `UNRESOLVED_MINEFIELD_DAMAGE_RECEIVED_POWER` |
| トキワシティジムを、ダメージカウンターが 1 つのポケモンに使ったとき（v0.57。VG1。英語版の「(or 1 if it only has 1)」を持ち込まない） | とりのぞく答えは止める（選ばないことは受け付ける）。`UNRESOLVED_VIRIDIAN_GYM_ONE_COUNTER` |
| クチバシティジムのコインと、p.309 の手順 4・5・ワザの失敗の順番（v0.57。VM1） | コインの前に `UNRESOLVED_VERMILION_GYM_ATTACK_ORDER` |
| 錯乱ジムで相手プレイヤーが使うトレーナーの説明が、使ったプレイヤーの番を書くとき（v0.57。CH1） | 相手が使うことを選ぶと `UNRESOLVED_CHAOS_GYM_BORROWED_TURN` |
| 場のレインボーエネルギーを、説明の「「X」エネルギー(カード)」として数える・選ぶ・当てはめるか（v0.58。RB1。支払いとエナジートランスの「草」は決まっている） | 結果が変わるとき、宣言・使用・つける前に `UNRESOLVED_RAINBOW_ENERGY_TYPE`。v0.200 から、カメックス（PMCG1-032）の［ハイドロポンプ］の追加のダメージだけは、「水」を供給するレインボーエネルギーを「水」エネルギーとして数える（カード文面と既存のルールに基づく実装解釈。[v0.200](hydro-pump-rainbow-rules-v10-v0.200.md)） |
| 手札・山札・トラッシュのレインボーエネルギーを、「「X」エネルギーカード」をつける効果で選べるか（v0.58。RB2。あまごいに CR-ENERGY-TRANS-RAINBOW を使わない） | v0.254 までは、選べるかもしれないとき `UNRESOLVED_RAINBOW_ATTACH_AS_TYPE`。v0.255 から止めない（実装解釈として、選べるものに入れない。山札の上からトラッシュしたカードの FV1 `UNRESOLVED_FERVOR_RAINBOW_ENERGY` も同じ。研究の問いは未解決のまま。[off-field-rainbow-v0.255.md](off-field-rainbow-v0.255.md)） |
| 場のレインボーエネルギーを、説明の「基本エネルギーカード」として選べるか（v0.58。RB3） | 選べるものが変わるとき `UNRESOLVED_RAINBOW_AS_BASIC_ENERGY_CARD`（v0.199 から、ミュウツーのエナジーコントロールの「特殊エネルギー以外」は、場のレインボーエネルギーを特殊エネルギーカードとして選べるものに入れない。[v0.199](energy-control-rainbow-v0.199.md)。v0.249 から、学習装置の「基本エネルギーカード」も同じ読みで、場のレインボーエネルギーを選べるものに入れない。[v0.249](exp-all-basic-only-v0.249.md)） |
| レインボーエネルギーの 10 ダメージに［カブトアーマー］を当てはめるか（v0.58。RB4。v0.57 の EX1 と同じ形の別の問い） | つける前に `UNRESOLVED_RAINBOW_DAMAGE_RECEIVED_POWER` |
| ［へんしん］のメタモンの「どの色としても使える」が、無色の特殊エネルギーにも当てはまるか（v0.58。TE2） | 払えるかが変わるワザは `UNRESOLVED_TRANSFORM_SPECIAL_ENERGY` |
| 「にげる」で、分けられない無色2個エネルギーで、にげるエネルギーより多く払えるか（v0.58。RT1） | エネルギー・コインの前に `UNRESOLVED_RETREAT_OVERPAY` |
| まきちらせ!ベトベトガスの止める範囲が、あとから場に出た・進化した・退化したポケモンも含むか（v0.59。GG1） | 効果のはたらく間に、特殊能力を持つポケモンを場に出す・進化・退化させる前に `UNRESOLVED_GOOP_GAS_NEW_POKEMON` |
| カツラの「1枚でなく2枚にする」が、2 回目の通常の操作でつける 2 枚目を許すか（v0.59。BL1。1 回の操作で 2 枚は受け付ける） | 2 回目の通常の操作を `UNRESOLVED_BLAINE_SECOND_ATTACH` |
| クリスタルビームの「エネルギーカードをつけることができない」が、場のエネルギーのつけかえ・［エネエネ］に当たるか（v0.59。CB1） | 受けたポケモンを移動先・つける先に選ぶと `UNRESOLVED_ATTACH_BLOCK_SCOPE` |
| ［エネエネ］の「場のポケモン」が相手のポケモンを含むか（v0.59。BZ1） | 相手のポケモンを選ぶと（自分のほかのポケモンがいなければ宣言の前に）`UNRESOLVED_BUZZAP_OPPONENT_TARGET` |
| ［エネエネ］でエネルギーになったカードが、説明の「「X」エネルギー(カード)」に当たるか（v0.59。BZ2。出すエネルギーの個数と色は決まっている） | 数える・選ぶ・つけたときの効果で答えが変わるとき `UNRESOLVED_BUZZAP_ENERGY_CARD_TYPE` |
| ［エネエネ］の「好きな色」に無色・悪・鋼が入るか（v0.59。BZ3。基本エネルギーの 6 色は止めない） | その色を選ぶと `UNRESOLVED_BUZZAP_COLOR` |
| 「ばける」でのせたマルマインのカードの［エネエネ］（v0.59。BZ4） | 宣言の前に `UNRESOLVED_BUZZAP_DISGUISED` |
| サンダーストームの控えのコインを、すべて投げてからダメージを与えるか、1 匹ずつか（v0.60。TS1。「とうめい」のコインがあいだに入るときだけ乱数の割り当てが変わる） | はたらいている「とうめい」の控えの後ろにほかの控えがいると、宣言の前に `UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER` |
| スピードスターの「相手の持っている」が、相手の場のほかのポケモンの特殊能力を含むか（v0.60。SS1。今の写しでは結果が変わらない） | コードのない問い `speed_star_scope`（読み方で結果が変わるときだけ止める。今は起こらない） |
| ［おとしあな］が「にげる」の手順のどの時点ではたらくか（v0.61。SH1。にげるポケモンがこんらん・受けるダメージがバトル場とベンチで違うときだけ結果が変わる） | エネルギーのトラッシュ・コインの前に `UNRESOLVED_SINKHOLE_TIMING` |
| ［ずらかる］がはたらく時点（v0.61。SC1。残りHPが「10」を通って変わる・ワザの途中でポケモンによる要素が残る・2 匹が同時・2 つの［おとしあな］の途中） | ワザの宣言の前・にげる・トレーナーのコインの前に `UNRESOLVED_SCRAM_TIMING` |
| 残りHPが「10」で力が消えていた［ずらかる］の力がもどったとき、はたらくか（v0.61。SC2） | その操作を受け付けない（ポケモンチェックは `Phase.HALTED`）。`UNRESOLVED_SCRAM_POWER_RESTORED` |
| 受けるダメージを変える効果（ちいさくなる・かたくなる・リフレクター・カブトアーマー・なぞのかべ）を、トレーナーのダメージ（バトル場は穴だらけ!）に当てはめるか（v0.61。TD1） | 量が変わるときだけ、コインの前に `UNRESOLVED_TRAINER_DAMAGE_REDUCTION` |
| 「みちづれ」で「きぜつ」するわるいギャラドスの［ファイナルビーム］（そのきぜつが「相手のワザによって」か。v0.61。HC2 と同じみちづれの問い） | ワザの宣言の前に `UNRESOLVED_DESTINY_BOND_KNOCKOUT`（v0.31 のコードのない問い `destiny_bond_with_ko_prevention` にコードを付けた） |
| ピジョンの「オウムがえし」の受けた「ワザ」が、ダメージの要素だけを受けなかったワザ・相手のワザを自分のワザとして使ったワザを指すか（v0.62。MM1） | ワザの宣言の前に `UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK` |
| ピジョンの「オウムがえし」で出すワザの必要なエネルギー・使うための条件をみたす必要があるか（v0.62。MM2。ピジョンで払え、条件をみたすときは処理する） | ワザの宣言の前に `UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS` |
| オニスズメの「オウムがえし」で続く効果（ねむり・こんらん・どく・持続する効果）を与えるときの「1回で消える」の読み方（v0.62。OM1） | ワザの宣言の前に `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT` |
| オニスズメの「オウムがえし」の「受けたダメージと効果」に、相手のワザ以外で受けたものを含むか（v0.62。OM2） | ワザの宣言の前に `UNRESOLVED_MIRROR_MOVE_NON_ATTACK` |
| ほかのワザで「あながくれ」を自分のワザとして使った記録が、ドリルホールの「使っていた」に当たるか（v0.62。ED1。今の写しでは起こらない） | コードのない問い（起こったら宣言の前に止める） |
| カツラのクイズ その3で、手札にワザを持つポケモンのカードがないとき使えるか（v0.63。QZ1） | 使う前に `UNRESOLVED_BLAINES_QUIZ_WITHOUT_POKEMON` |
| カツラのクイズ その1で、手札に「ポケモン」のカードがないとき使えるか（v0.129。QZ1 と同じ問い） | 使う前に `UNRESOLVED_BLAINES_QUIZ_WITHOUT_POKEMON` |
| たたきつけろ!挑戦状で、選べるたねポケモンがあるのに 0 枚を選べるか（v0.63。v0.31 の HC5 と同じ問い） | その答えを `UNRESOLVED_DISCARD_ANY_NUMBER_ZERO` で受け付けない（決定は待ったまま） |
| 変わり身の術の入れ替えと、宣言のあと・ワザの要素の前のコイン（手順 4・こんらん・クチバシティジム）のどちらが先か（v0.65。NT1） | 変わり身の術を使える状態で、そのコインがあるワザの宣言の前に `UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER` |
| 変わり身の術のついたポケモンを、ついているカードといっしょに山札・手札にもどすとき、このカードもいっしょにもどすか、トラッシュするか（v0.65。NT2） | 状態を変える前（ワザは宣言の前）に `UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON` |
| トレーナーカードを使えない効果がはたらいているときに、ついている変わり身の術の入れ替えを使えるか（v0.65。NT3） | 入れ替えを選ぶと `UNRESOLVED_NINJA_TRICK_UNDER_TRAINER_BAN`（使わないことはできる） |
| ワザの途中の入れ替え（変わり身の術・［にげこむ］）で、ワザを使っている［へんしん］のメタモンの今の姿が変わるとき（v0.65。RX1） | その控えを選ぶと `UNRESOLVED_REACTIVE_SWITCH_TRANSFORMED_ATTACKER` |
| カスミのドククラゲが自分のワザの中で返す効果のダメージを受けたとき、［にげこむ］を使えるか（v0.65。FL1） | 使うを選ぶと `UNRESOLVED_FLEE_DURING_OWN_ATTACK` |
| ［ベンチガード］でかわりに受ける 10 を、サイドンの弱点・抵抗力・受けるダメージを変える効果で計算し直すか（v0.65。BG1） | 計算し直すかで量が変わるサイドンを選ぶと `UNRESOLVED_BENCH_GUARD_RECOMPUTE` |
| ［ベンチガード］で、もとのポケモンの受けるダメージが 0 になるとき、そのポケモンの「ダメージを受けたとき」の効果・こんじょうがはたらくか（v0.65。BG2） | その答えを `UNRESOLVED_BENCH_GUARD_ZERO_DAMAGE_REACTION` |
| 同じワザのダメージで HP 以上になったポケモンが、そのワザの最中に［にげこむ］・［ベンチガード］を使えるか（v0.65。KD1） | そのポケモンの特殊能力を使う答えを `UNRESOLVED_REACTION_BY_KNOCKED_OUT_POKEMON` |
| ［にげこむ］のあと、かわりに出たポケモンがそのワザのダメージを受ける（v0.65。FL0。今の写しでは GK1 が先に止める）・`guarded_damages` を使わない要素で［ベンチガード］を聞く（BG0。今の写しでは起こらない） | コードのない問い（起こったら宣言の前に止める） |
| お上品攻撃で、5 段階のダメージを 0 より小さくできるか（そのあとにダメージを増やす効果があり、結果が変わるとき。v0.66。CA1） | ワザの宣言の前に `UNRESOLVED_CHARITY_BELOW_ZERO` |
| ナツメのESPのやり直しが、説明が相手プレイヤーに投げさせるコインを含むか・だれが投げ直すか（v0.66。ES1） | やり直すを選ぶと `UNRESOLVED_ESP_OPPONENT_COIN_TOSS` |
| ナツメのESPが 2 枚以上ついているときのやり直しの回数（v0.66。ES2） | やり直すを選ぶと `UNRESOLVED_ESP_MULTIPLE` |
| ナツメのESPをつけたポケモンが「ナツメのポケモン」でなくなったとき（v0.66。ES3） | やり直すを選ぶと `UNRESOLVED_ESP_HOLDER_NOT_SABRINAS` |
| 1 つのワザで説明文のコインを 2 回に分けて投げるときのナツメのESP（v0.66。ES0。今の写しでは起こらない） | 問い `esp_separate_coin_tosses`（コードなし） |
| マチスの秘策でうらにして出したカードの、うらのあいだは決まらない項目（名前・HP・タイプ・弱点・抵抗力・にげる・ワザ・カードの id）を、おもてにしないまま読む処理（名前・タイプで数える・選ぶ効果、［へんしん］が写すなど。v0.67。FD1） | そのコマンドを `UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY`（本当のカードによらず同じ理由） |
| 場にロケット団の爆発ジムがあるときに、マチスの秘策でうらにして出すことが「手札から「たねポケモン」のカードをベンチに出す時」に当たるか（v0.67。FD2） | 出すカードを選ぶと `UNRESOLVED_SECRET_PLAN_MINEFIELD`（出さないことはできる） |

v0.3d で、上の表の v0.2b〜v0.3c の事項を原典で調べ直しました（[unresolved-rulings-v0.3d.md](unresolved-rulings-v0.3d.md)）。どれも決められないので、止める処理を維持しています。v0.2f の「ワザで自分に与えるダメージに弱点・抵抗力を計算するか」は、p.90 の解説から SUPPORTED（計算する）にしたので、この表から外しました（[v0.3d の章](#v03d-で確かめたこと特殊状態の総合検証未解決の裁定)）。

根拠と検討は [trainers-v0.2b.md](trainers-v0.2b.md)、[self-damage-v0.2f.md](self-damage-v0.2f.md)、[pokemon-check-v0.3a.md](pokemon-check-v0.3a.md)、[special-conditions-v0.3a.md](special-conditions-v0.3a.md)、[sleep-paralysis-v0.3b.md](sleep-paralysis-v0.3b.md)、[confusion-v0.3c.md](confusion-v0.3c.md)、[confusion-attacks-v0.3c.md](confusion-attacks-v0.3c.md)、[retreat-confusion-v0.3c.md](retreat-confusion-v0.3c.md)、[pokemon-check-v0.3b.md](pokemon-check-v0.3b.md)。


## v0.2a で加えた構造

ルール・カードの対応範囲は変わっていません。ここにあるのは、将来の機能のための構造です。

### 実装済み・テスト済み

| 項目 | テスト |
|---|---|
| v0.1 と同じ対戦の結果（v0.1 で記録した 15 の場面を再生し、コマンドの受け付け・拒否、最後の状態、イベントログの内容と順序が完全に同じ） | test_compat_v0_1.py |
| 効果の登録表: 対戦用のワザ 13 と、ヒトカゲの「ひっかく」を、効果のないワザ（`DamageOnly`）として明示的に登録 | test_effects.py `DefaultRegistryTest` |
| 登録のないワザは、説明文がなくても使えない（デッキにも入れられない） | test_effects.py `UnregisteredTest` |
| 説明文があっても、実装が登録されていれば使える（登録した実装が処理する） | test_effects.py `RegisteredWithTextTest`（テスト専用の実装） |
| 効果のあるワザを、効果のない実装に登録しても使えない。登録したワザ名がデータと違えば使えない | test_effects.py `RegisteredWithTextTest` |
| 同じ名前のワザでも、カードが違えば別の登録（ワザ名は識別子ではない） | test_effects.py `SameNameDifferentCardTest` |
| 登録したカードには『オフィシャルブック2000』との照合の記録がある | test_effects.py `test_every_registration_is_backed_by_a_verification_record` |
| 保留中の決定: サイドを取る・バトル場に出すを共通の決定で処理。`TakePrize`・`PromoteActive` は互換の形として残し、`ResolveDecision` と同じ結果 | test_decisions.py `EngineDecisionsTest` |
| 決定の検査: 決定するプレイヤー、決定の番号、選べないもの、選ぶ数、重複、待っている間の無関係な操作。拒否しても状態は変わらない | test_decisions.py `InvalidDecisionTest`・`RandomAnswersTest` |
| 複数段階の決定と、選んだあとの再開。決定の途中の状態の複製・pickle | test_decisions.py `MultiStepDecisionTest`（テスト専用の 2 段階の効果） |
| 場のポケモンの番号: 場に出たときに付く、重ならない、にげる・交代で変わらない、場を離れると無効、もう一度場に出ても使い回さない、複製・pickle で変わらない | test_pokemon_id.py |
| 乱数の状態の複製・保存・復元（JSON）と、指紋の区別。対戦準備のあとに乱数を使わないこと | test_rng_and_serialize.py |
| 状態の辞書の形式 2（形式 1 に項目を加えただけ） | test_rng_and_serialize.py `SerializeFormatTest` |
| 不変条件: 場のポケモンの番号、段階、決定と段階・場の形の整合性（毎回の `apply_command` で検査） | test_pokemon_id.py `InvariantTest`、test_decisions.py `DecisionInvariantTest`、ほかのすべてのテスト |
| 段階×コマンド（`ResolveDecision` と `Phase.DECISION` を加えた） | test_state_integrity.py `PhaseCommandMatrixTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| `Phase.DECISION`（ワザの効果の途中の決定） | 製品の登録表に、決定を出すワザの実装はまだない。テスト専用の効果でだけ起こる（トレーナーの決定は v0.2b で製品のカードでも起こる） |
| ワザの後の、すべての場のポケモンのきぜつの判定（相手 → 自分） | v0.1 のカードできぜつするのは相手のバトル場のポケモンだけ。ほかのポケモンのきぜつは、テスト専用の効果でだけ起こる（v0.2f から、でんげきで自分のバトル場のポケモンもきぜつする。ベンチのきぜつは今もテスト専用） |
| 両方のプレイヤーが同時にサイドを取る場合の順番（番のプレイヤーが先） | v0.1 のカードでは起こらない。原文では番のプレイヤーが順番を決める（p.325）が、その選択は未実装（v0.2f: でんげきで起こる。選択を出さない理由を確かめた。[v0.2f の章](#v02f-で加えたもの自分へのダメージと同時のきぜつ)） |

### 未実装

- 特殊エネルギー・ポケモンパワーの実装を登録する欄（トレーナーの欄は v0.2b で加えた）
- `EvolvePokemon`・`UsePokemonPower` の処理（受け取ると `UnsupportedError`。`PlayTrainer` は v0.2b、`EvolvePokemon` は v0.4a で対応）
- コインを投げる関数（乱数の仕組みはある）
- 進化に必要な、カードの重なり（`PokemonInPlay` はカード 1 枚）→ v0.4a で `evolution_stack` を加えた
- 場のポケモンの番号で指すコマンドの項目（`ResolveDecision` 以外）、ログの `pokemon_id`
- 見る人ごとの状態の形（非公開の情報）、合法な操作の一覧、状態を辞書からもどす処理（[アーキテクチャ 6 章・8 章](architecture-v0.2a.md)）
- 入れ子の決定（決定の続きを積む仕組み）

## v0.2b で加えたもの（トレーナー）

対応したトレーナーは、マサキ（PMCG1-074）・きずぐすり（PMCG1-071）・ポケモンいれかえ（PMCG1-073）の 3 枚です。カードごとの原典照合・裁定の分類・コード・テストの対応は [trainers-v0.2b.md](trainers-v0.2b.md)、設計は [architecture-v0.2b.md](architecture-v0.2b.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| トレーナーの登録表（カード id で登録、名前・文面の照合、最新の説明の記録） | p.6、p.254 | test_trainers.py `TrainerRegistryTest` |
| 登録のないトレーナーは使えない（デッキにも入れられない。効果がないものとして処理しない） | — | test_trainers.py `test_unregistered_trainer`・`TrainerRegistryTest`、test_cards.py、test_deck.py |
| `PlayTrainer`: 自分の番・手札にある・トレーナーである・登録がある・MAIN、の検査。拒否しても状態は変わらない | p.309、p.310 | test_trainers.py `PlayTrainerTest` |
| 使う順番（見せる・名前を伝える・説明にしたがう）、使ったらトラッシュ、1 番に何枚でも、使っている最中はほかの操作ができない | p.310 | test_trainers.py `PlayTrainerTest`・`TrainerDecisionTest`、test_trainer_games.py |
| マサキ: 自分の山札の上から 2 枚。足りなければ引けるだけ（1 枚・0 枚）、負けにならない。山札切れの負けは番の最初だけ | p.254、p.309、p.311、p.312 | test_trainers.py `BillTest` |
| きずぐすり: 自分の場（バトル場・ベンチ）の 1 匹、ダメージカウンターを 2 個（1 個なら 1 個）とりのぞく。数は選べない | p.254、p.312、p.319、p.320 | test_trainers.py `PotionTest` |
| ポケモンいれかえ: 自分のベンチの 1 匹とバトル場を入れ替える。にげるエネルギーを払わない。ついているカード・ダメージ・場のポケモンの番号はいっしょに移る。にげるの前後に使える | p.254、p.311、p.325 | test_trainers.py `SwitchTest` |
| 対象の選択は保留中の決定（`ResolveDecision`、場のポケモンの番号）。他人の決定・古い決定の番号・二重送信・不正な対象を拒否。複製・deepcopy・pickle・乱数の JSON の復元のあとも再開できる | — | test_trainers.py `TrainerDecisionTest` |
| 使用中のトレーナーカード（`trainer_in_use`）の保存則と、決定・段階との整合性（毎回の `apply_command` で検査） | p.310 | test_trainers.py `test_broken_trainer_state_is_detected`、ほかのすべてのテスト |
| 状態の辞書の形式 3（`trainer_in_use`）。形式 1・2 は使用中のトレーナーがあると書き出さない | — | test_trainers.py `test_card_is_in_use_during_the_decision_then_discarded` |
| トレーナーを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで。3 枚とも使って効果を解決し、番を続ける。同じ入力なら同じ結果 | — | test_trainer_games.py `FullGameWithTrainersTest` |
| 先攻の最初の番にトレーナーを使える | 規定がない（p.309・p.310） | test_trainer_games.py `FirstTurnTrainerTest` |
| でたらめなコマンド（トレーナー・決定を含む）で状態が壊れない | — | test_trainer_games.py `RandomCommandsWithTrainersTest` |
| v0.1 の対戦結果（参照データの最後の状態・ログ）と乱数の固定値が変わらない | — | test_compat_v0_1.py、test_reproducibility.py |

### 部分対応

| カード | 対応 | 止める場合（原典で決められない。`UnsupportedError`） |
|---|---|---|
| マサキ | 原典で決まる場合はすべて | なし |
| きずぐすり | ダメージのあるポケモンを選ぶ場合 | 自分の場にダメージのあるポケモンがいない（`UNRESOLVED_POTION_WITHOUT_DAMAGE`）、ダメージのないポケモンを選ぶ（`UNRESOLVED_POTION_UNDAMAGED_TARGET`） |
| ポケモンいれかえ | 控えポケモンがいる場合 | 控えポケモンがいない（`UNRESOLVED_SWITCH_WITHOUT_BENCH`） |

### 未実装

- ほかのトレーナー（使うための条件があるもの、つけて使うもの（v0.2c でプラスパワーを対応）、スタジアム、きぜつを起こすものなど）
- 同じタイミングのことがらの順番を番のプレイヤーが選ぶ処理（p.325）。両方のプレイヤーがサイドを取る順番は、番のプレイヤーから順に固定している（実装上の仮定。今の対応カードでは起こらない。[trainers-v0.2b.md 6 章](trainers-v0.2b.md)）
- 持続する効果・「バトル場をはなれられない」状態と、ポケモンいれかえの関係（p.311・p.325。状態そのものが未実装）。どく（v0.3a）・ねむり・マヒ（v0.3b）は、ポケモンいれかえでベンチに戻ったら消える。ねむり・マヒのポケモン（にげるを宣言できない）もポケモンいれかえでは入れ替える（p.325。v0.3b）
- 見る人ごとのログ・状態（`draw` の `cards` などを伏せる。[architecture-v0.2b.md 9 章](architecture-v0.2b.md)）

### 原典未確認

- トレーナー 3 枚の図版の版（上の「原典未確認」の表）
- トラッシュする時点を「説明にしたがい終わったあと」としたこと（p.310 の「使った」からの読み。3 枚では結果に影響しない。SUPPORTED）
- ポケモンいれかえで、ついているカード・カウンターがいっしょに移ること（p.311 のにげるの手順の中の一般的な文からの読み。SUPPORTED）

## v0.2c で加えたもの（プラスパワー）

対応したトレーナーは、プラスパワー（PMCG1-081）です。原典照合・裁定の分類・コード・テストの対応は [pluspower-v0.2c.md](pluspower-v0.2c.md)、設計は [architecture-v0.2c.md](architecture-v0.2c.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| プラスパワーの登録（カード id、照合した名前・文面、最新の説明・出典 p.257） | p.6、p.257 | test_pluspower.py `PlusPowerRegistryTest`、test_trainers.py `TrainerRegistryTest` |
| `PlayTrainer` で使い、自分の対戦ポケモンにつく（使いすてではない）。不正な操作は状態を変えない | p.257、p.310、p.313 | test_pluspower.py `PlayPlusPowerTest` |
| ダメージ計算の 5 段階で +10（弱点・抵抗力のあと。途中の 0・マイナスはそのまま続ける。2 段階で 0 以下なら加わらない） | p.321 | test_pluspower.py `DamageStepTest`・`PlusPowerAttackTest` |
| 複数枚は 5 段階でそれぞれ +10 | p.310、p.321（SUPPORTED） | test_pluspower.py `test_several_pluspowers_add_up_at_step_5`・`test_resistance_with_pluspower_in_a_game` |
| 使った番の終わりにトラッシュ（ワザのあと・ワザなし・にげたあと・ポケモンいれかえのあと・きぜつさせたあと）。1 回だけ | p.257、p.309、p.323 | test_pluspower.py `TurnEndTest` |
| にげる・ポケモンいれかえで、ついているカードはポケモンといっしょに移る。同じ番にバトル場にもどれば効果がある | p.311、p.313、p.321（SUPPORTED） | test_pluspower.py `TurnEndTest`・`CombinationTest` |
| 勝敗が決まったら、番の終わりは来ない（ついたまま。勝敗のあとに効果の処理をしない） | p.311、p.323（SUPPORTED） | test_pluspower.py `test_last_prize_wins_and_the_game_ends_without_a_turn_end` |
| ついているポケモンがきぜつしたら、いっしょにトラッシュ | p.323 | test_pluspower.py `KnockOutWithAttachedTrainerTest`（テスト専用の効果） |
| ついているトレーナーの保存則・有効期限・登録の不変条件 | p.313 | test_pluspower.py `PersistenceTest` |
| 状態の辞書の形式 4（ついているトレーナー）。形式 1〜3 は拒否 | — | test_pluspower.py `PersistenceTest` |
| マサキ・きずぐすり・ポケモンいれかえとの組み合わせ。v0.2b の未解決の場面は変わらない | — | test_pluspower.py `CombinationTest` |
| プラスパワーを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで。同じ入力なら同じ結果。乱数を使わない | — | test_pluspower_games.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| ついているトレーナーがきぜつでトラッシュされる処理 | プラスパワーは使った番の終わりにトラッシュするので、ついたままきぜつすることは今の対応カードではない。テスト専用の効果（次の番までつく）で確かめた |
| ダメージ計算の 2・6・7・8 段階の変更効果 | 段階の位置と、7 段階に受けるポケモンについているカードの効果を集める処理だけ。対応カードがない |

### 未実装

- 自分自身・控えポケモンへのダメージ（そのワザがない。プラスパワーは控えへのダメージを変えず、自分へのダメージには加わる。p.257）。自分へのダメージは v0.2f で対応した
- 加算でないダメージ変更効果と、同じ段階の順番を選ぶ決定（2・5・6 段階はワザを使うプレイヤー、7・8 段階は受けるプレイヤー。p.321）
- ワザによる持続する効果（ベンチに戻る・進化・場を離れると消える。pp.322〜323）
- ディフェンダー・特殊エネルギー・スタジアム・ポケモンのどうぐ

### 原典未確認・未解決

- UNRESOLVED の事項はありません（[pluspower-v0.2c.md 5 章](pluspower-v0.2c.md)）。
- p.257 の解説の「ワザのダメージが与えられなかったら、効果はなくなります」は、p.321 の手順（途中の 0・マイナスを認める）と矛盾しない読み方をした（[pluspower-v0.2c.md 3 章の注記](pluspower-v0.2c.md)）。

## v0.2d で加えたもの（コイントスとみだれづき）

対応したのは、コイントス（p.319）と、ドードー（PMCG1-061）のワザ「みだれづき」です。原典照合・裁定の分類・コード・テストの対応は [coin-rules-v0.2d.md](coin-rules-v0.2d.md)（コイントス）と [coin-attacks-v0.2d.md](coin-attacks-v0.2d.md)（みだれづき）、設計は [architecture-v0.2d.md](architecture-v0.2d.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| コイントス: 「おもて」か「うら」。対戦の乱数だけで決まり（1 枚 1 回 `getrandbits(1)`）、プレイヤーは選べない | p.319 | test_coins.py `CoinSideTest`・`FlipCountTest`・`test_rng_for_coins_is_test_only` |
| 2 枚以上は 1 枚ずつ、投げた順。余分に乱数を使わない | p.231、p.319（SUPPORTED） | test_coins.py `FlipCountTest`・`test_one_bit_per_coin_and_1_is_heads` |
| 投げる枚数・プレイヤーの誤り（効果の実装の誤り）は、乱数を使う前に `ValueError` | — | test_coins.py `test_invalid_count_is_an_implementation_error_and_uses_no_randomness` |
| 1 枚ごとのログ `coin_flip`（プレイヤー・効果・カードの uid・場のポケモンの番号・何枚目・結果） | — | test_coins.py `CoinLogTest`、test_coin_attacks.py `CoinLogInAttackTest` |
| コインの固定値（Python 3.11・3.12・3.13 で同じ） | — | test_coins.py `GoldenCoinTest`、test_coin_games.py `GoldenCoinGameTest` |
| 複製・`deepcopy`・`pickle`・乱数の JSON の保存と復元で、続きのコインが同じ。対戦どうしで乱数を共有しない。グローバルな乱数を使わない | — | test_coins.py `CoinRngTest`、test_coin_games.py `test_resume_from_a_copy_made_before_the_coins`・`test_save_the_rng_after_the_coins_and_continue` |
| 不正なコマンド・未対応・原典未解決・終わった対戦・止めた対戦・決定待ちでは、状態も乱数も変わらない。コインのあとで止まっても同じ | p.309 | test_coin_attacks.py `InvalidCommandsUseNoRandomnessTest`・`ErrorAfterFlippingTest`、test_coin_games.py `RandomCommandsWithCoinsTest` |
| みだれづきの登録（カード id・ワザの位置、照合した名前・説明文、最新の説明・出典 p.231）。登録の誤りを見つける | p.6、p.231 | test_coin_attacks.py `RegistrationTest` |
| みだれづき: コイン 2 枚、「おもて」の数×10 を相手の対戦ポケモンに。無色 1 | p.231、p.320 | test_coin_attacks.py `FuryAttackDamageTest` |
| 「おもて」0 枚: 2 段階のあとで計算を終え「ダメージを与えなかった」（弱点・抵抗力・プラスパワーは計算しない）。ワザの失敗ではないが、ワザは使ったことになり番は終わる | p.320、p.321、p.323 | `test_all_tails_is_no_damage_not_a_failure`、test_coin_pluspower.py `test_all_tails_with_pluspower_is_no_damage` |
| 弱点・抵抗力・プラスパワー（1 枚・複数枚）との計算の順番。ちょうど HP できぜつ・サイド・勝ち | p.257、p.321、p.323 | test_coin_attacks.py `KnockOutTest`、test_coin_pluspower.py |
| ドードーの弱点（雷）・抵抗力（闘 −30）・にげる 0 | p.231、p.315 | test_coin_attacks.py `DoduoAsDefenderTest` |
| ドードーを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（8 つの seed）。乱数を使うのはコインだけ。同じ入力なら同じ結果 | — | test_coin_games.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 弱点・抵抗力が無色のポケモンへのみだれづき | 今の対応カードにはいない。テスト専用のカード（ヒトデマンの記録を写して弱点・抵抗力だけを変えたもの）で計算の順番を確かめた |
| コインを投げたあとで、原典で決められない場合・エンジンの不具合で止まる処理 | みだれづきでは起こらない。テスト専用の効果で確かめた |

### 未実装

- ほかのコインのワザ（特殊状態・自分へのダメージ・「うら」で失敗・追加ダメージ・連続コイントス）と、コインを使うトレーナー（自分へのダメージのうち、でんげきは v0.2f で対応した）
- ワザの「失敗」（p.323「12 ワザの失敗」。ベイビィポケモンのルールなど）
- こんらんのコイン（p.309・p.311）。ねむりのコイン（ポケモンチェックの 3。p.322・p.323）は v0.3b、こんらんのコインは v0.3c で対応した
- ゲーム状態全体の JSON からの読み込み（乱数だけは保存・復元できる）

### 原典未確認・未解決

- UNRESOLVED の事項はありません（[coin-rules-v0.2d.md 2 章](coin-rules-v0.2d.md)、[coin-attacks-v0.2d.md 5 章](coin-attacks-v0.2d.md)）。
- ワザの説明のコインを誰が投げるかの明文はない。こんらん・ねむり・ベイビィの規定から、ワザを使うポケモン側として記録する（SUPPORTED。結果には影響しない）。
- コインの確からしさを数で書いた記述はない（p.319 の「ずる」の記述から、同じ確からしさとした。SUPPORTED）。
- p.231 の図版が第1弾の初版の印刷かは確かめていない（図版に ○30 がある）。ワザの説明の書き方が kyuura の写しと違う（意味は同じ）。収録（スターターパック・イントロパック）の書き方が違う（[coin-attacks-v0.2d.md 6 章](coin-attacks-v0.2d.md)）。

## v0.2e で加えたもの（ディフェンダー）

対応したトレーナーは、ディフェンダー（PMCG1-079）です。原典照合・裁定の分類・コード・テストの対応は [defender-v0.2e.md](defender-v0.2e.md)、設計は [architecture-v0.2e.md](architecture-v0.2e.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ディフェンダーの登録（カード id、照合した名前・文面、最新の説明・出典 p.257） | p.6、p.257 | test_defender.py `DefenderRegistryTest`、test_trainers.py `TrainerRegistryTest` |
| `PlayTrainer` で使う。不正な操作（番・プレイヤー・カード・段階・決定待ち・終わった対戦・止めた対戦）は状態も乱数も変えない | p.310 | test_defender.py `PlayDefenderTest` |
| 自分の場（バトル場・ベンチ）のポケモンを選ぶ決定。相手のポケモン・存在しない番号・古い決定・別のプレイヤー・二度目の答えは拒否。複製した状態でも同じ結果 | p.257、p.313 | test_defender.py `ChooseTargetTest` |
| カードは手札 → 使用中 → ついている、の 1 か所だけにある | p.310、p.313 | `test_card_is_in_exactly_one_place` |
| ダメージ計算の 7 段階で −20（弱点・抵抗力・プラスパワーのあと。途中のマイナスはそのまま。最後に 0 以下なら 0）。複数枚はそれぞれ −20。与えるダメージは変えない | p.257、p.321 | test_defender.py `DefenderDamageTest` |
| みだれづき（コイン）と組み合わせる。「おもて」0 枚は 2 段階で終えるので 7 段階に進まない。乱数はコインのぶんだけ | p.231、p.321 | test_defender.py `CoinAttackAgainstDefenderTest` |
| 次の相手の番の終わりにトラッシュ（使った番の終わりではない。ワザを使わずに番を終えても同じ。ポケモンチェックの前）。そのあとは効果がない | p.257、p.309、p.323 | test_defender.py `DefenderExpiryTest` |
| プラスパワーとディフェンダーが同じポケモンについても、それぞれの期限でトラッシュする。両方のプレイヤーのカードが同じ番の終わりにトラッシュされる | p.257 | `test_pluspower_and_defender_on_the_same_pokemon_expire_separately`・`test_both_players_cards_expire_at_the_end_of_the_same_turn` |
| ベンチのポケモンにつける。にげる・ポケモンいれかえでいっしょに移り、同じ番にバトル場にもどれば効果がある | p.311、p.313 | `test_on_the_bench`・`test_retreat_moves_the_card`・`test_switch_moves_the_card` |
| きぜつしたらいっしょにトラッシュ（1 回だけ。期限の処理と重ならない）。最後のサイドで勝ち | p.323 | test_defender.py `KnockOutWithDefendersTest`・`test_last_prize_wins_and_the_card_goes_with_the_pokemon` |
| 勝敗が決まったら（相手の番の最初の山札切れ・最後のサイド）、番の終わりは来ないのでついたまま | p.309、p.311、p.323 | `test_game_ends_before_the_opponent_turn_ends`・`test_game_won_with_the_card_on_the_bench` |
| 状態の辞書の形式 4（発生源・持ち主・対象・期限）。形式 1〜3 は拒否。複製・`deepcopy`・`pickle` | — | test_defender.py `DefenderStateTest` |
| 有効期限の上限・使った番の持ち主・番の順番の不変条件 | p.309 | `test_broken_expiry_is_detected`・`test_turn_order_is_checked` |
| ディフェンダーを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（8 つの seed）。相手の番のダメージが減ったことをログで確かめる。プラスパワー・みだれづきとの組み合わせ。同じ入力なら同じ結果。乱数はコインだけ | — | test_defender_games.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| ディフェンダーをつけたポケモンが、対戦の中できぜつする場面 | 統合テストの 8 局では起こらなかった（リポジトリの外で行った負荷テストの 120 局では 6 回起きた）。盤面を直接作るテストで確かめた |
| 無色が抵抗力のポケモンへのみだれづき + ディフェンダー | テスト専用のカード（v0.2d と同じ）で計算の順番を確かめた |

### 未実装

- 自分のワザで自分が受けるダメージへの −20（p.257 の解説。そのワザがない）。v0.2f で対応した（でんげき）
- ベンチのポケモンが受けるワザのダメージへの −20（そのワザがない。ベンチへのダメージの計算を原典で確かめる必要がある）
- 7 段階の加算でない効果（鋼エネルギーなど）と、ワザを受けるプレイヤーが順番を選ぶ決定
- 第1弾の印刷の文面どおりの処理（効果の終わりとカードを捨てる時点が別）。2000.02.14版では使わない

### 原典未確認・未解決

- UNRESOLVED の事項はありません（[defender-v0.2e.md 2 章](defender-v0.2e.md)）。
- 印刷の文面と最新の説明の違いは CONFLICT として記録し、p.6 により最新の説明にしたがった。
- p.257 の図版は記号のある版で、第1弾の版ではない。kyuura にディフェンダーの文面の変更（印刷の文面と最新の説明）を分けた記録がない（[defender-v0.2e.md 6 章](defender-v0.2e.md)）。

## v0.2f で加えたもの（自分へのダメージと同時のきぜつ）

対応したカードは、ピカチュウ（PMCG1-035）の「かじる」「でんげき」です。原典照合・裁定の分類・コード・テストの対応は [self-damage-v0.2f.md](self-damage-v0.2f.md)（自分へのダメージ）、[simultaneous-ko-v0.2f.md](simultaneous-ko-v0.2f.md)（同時のきぜつ）、[pikachu-v0.2f.md](pikachu-v0.2f.md)（カード）、設計は [architecture-v0.2f.md](architecture-v0.2f.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ピカチュウの登録（かじる: 説明文なし。でんげき: 照合した説明文・最新の説明・出典 p.125）。間違った登録の検出 | p.6、p.125 | test_self_damage.py `PikachuRegistrationTest`、test_effects.py |
| でんげきの要素の順番（相手に 30 → コイン 1 枚 → 「うら」なら自分に 10）。「おもて」なら自分へのダメージはない。エネルギーが足りなければ使えず、コインも投げない | p.125、p.309、p.320 | test_self_damage.py `ThunderJoltTest` |
| 自分へのダメージを p.321 の順番で計算する。プラスパワー（5 段階）・ディフェンダー（7 段階）を一度ずつ（1・2 枚とその組み合わせ）。相手のディフェンダーは自分へのダメージを変えない | p.257、p.321 | test_self_damage.py `SelfDamageModifierTest` |
| 自分のきぜつ（ちょうど HP、1 つ足りない、ディフェンダーで防ぐ、プラスパワーできぜつ）。相手がサイドを取る。ベンチがなければ負け。相手の最後のサイドなら相手の勝ち | p.312、p.323 | test_self_damage.py `SelfKnockOutTest`・`test_defender_prevents_self_knock_out`・`test_pluspower_causes_self_knock_out` |
| 同時のきぜつ: ワザの要素をすべて処理してから判定。両方をトラッシュ（ついているカードもそれぞれ）。ログ `simultaneous`。サイドは番のプレイヤー → 相手、バトル場は番でないプレイヤー → 番のプレイヤー（番がどちらでも） | p.309、p.323、p.324 | test_simultaneous_ko.py `BothKnockedOutTest`・`PromotionOrderOnOpponentTurnTest` |
| サイドを取る順番の正規化（逆の順でも、選べるもの・状態・結果が同じ） | p.312、p.325 | test_simultaneous_ko.py `PrizeOrderTest` |
| サイド・バトル場の決定のあいだのほかの操作の拒否。そのあいだ乱数を使わない | p.309 | test_simultaneous_ko.py `PrizeAndPromotionDecisionTest` |
| p.311 の表の 9 行すべてと本文の場合（サドン・デスを含む）を、同時のきぜつで起こす | p.311、p.324 | test_simultaneous_ko.py `WinTableTest` |
| 原典で決められない場合（自分のタイプが自分の弱点・抵抗力のタイプ）は、コインの前に止める（「おもて」「うら」どちらの乱数でも）。コインのあとで止まっても渡した状態・乱数は変わらない | p.321、p.322 | test_self_damage.py `UnresolvedSelfWeaknessTest` |
| 不正な操作（番・プレイヤー・ワザの位置・未登録・決定待ち・終わった対戦・止めた対戦）は状態も乱数も変えない | — | test_self_damage.py `InvalidCommandsTest` |
| ピカチュウを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（8 つの seed）。自分のきぜつ・同時のきぜつ・両方のバトル場への交代・サドン・デスが起こる。ログの要素の順番・変更効果・サイド・交代を確かめ、最後の状態から表の判定をやり直す。同じ入力なら同じ結果。乱数はコインだけ | — | test_pikachu_games.py `FullGameWithPikachuTest` |
| サドン・デスになる対戦の固定値（seed 9。Python 3.11・3.12・3.13） | p.311 | test_pikachu_games.py `GoldenSuddenDeathGameTest` |
| 正しい操作とでたらめな操作を混ぜても状態が壊れない（12 の seed） | — | test_pikachu_games.py `RandomCommandsWithPikachuTest` |

### 部分対応

| 項目 | 状況 |
|---|---|
| ワザで自分に与えるダメージの弱点・抵抗力 | v0.2f〜v0.3c: 関係しない場合（自分のタイプが自分の弱点・抵抗力のタイプと違う）は計算し、関係する場合は `UNRESOLVED_SELF_DAMAGE_WEAKNESS_RESISTANCE` で止めた。**v0.3d から、いつも計算する**（p.90 の解説。SUPPORTED）。対応カード（ピカチュウ）では結果は同じ |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 自分のタイプが自分の弱点・抵抗力のタイプのポケモンで止める処理 | 対応カードにはない。テスト専用のカード（ピカチュウの写しのタイプ・弱点・抵抗力を変えたもの）で確かめた |
| ベンチのポケモンのきぜつ（同時のきぜつを含む） | 判定は場のすべてのポケモンについて行うが、ベンチにダメージを与えるワザがない |

### 未実装

- 控えポケモンへのダメージ（p.320 のダメージの (2)・(4)）。受けるポケモンを選ぶ手順、控えへのダメージの計算（弱点・抵抗力・プラスパワーを計算しない。p.257）の照合が要る
- ほかの自分へのダメージのワザ（エレブー「かみなりパンチ」のダメージの目安「+」、サンダー「かみなり」など）。カードのページと照合していない
- こんらんの自分へのダメージ（v0.3c で対応した。ワザの説明による自分へのダメージとは別の計算。[confusion-attacks-v0.3c.md](confusion-attacks-v0.3c.md) 5 章）
- サイドを取る順番を番のプレイヤーが選ぶ決定（p.325。結果が変わらないので出していない）
- サドン・デスの延長戦（`Phase.SUDDEN_DEATH` で止める。v0.134 から `StartSuddenDeath` で始める）
- ライチュウへの進化（v0.4a で 1 進化を実装したが、ライチュウは未照合・未登録。ワザ「こうそくいどう」は持続する効果）

### 原典未確認・未解決

- UNRESOLVED: ワザの説明による自分へのダメージに弱点・抵抗力を計算するか（関係する場合だけ止める。[self-damage-v0.2f.md 2 章](self-damage-v0.2f.md)）。
- p.125 のピカチュウの図版には ○ の中の数字（13）があり、第1弾の初版の図版かはこの画像からは決められない（文面は kyuura の写しと一致）。
- kyuura に、2000年のルールでのワザによる自分へのダメージの記録がない。ピカチュウの収録商品の書き方が違う（kyuura「スターターパック」、p.125「イントロパック」）（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.3a で加えたもの（特殊状態・どく・ポケモンチェック）

対応したカードは、ビードル（PMCG1-004）の「どくばり」です。原典照合・裁定の分類・コード・テストの対応は [special-conditions-v0.3a.md](special-conditions-v0.3a.md)（特殊状態・どく）、[pokemon-check-v0.3a.md](pokemon-check-v0.3a.md)（ポケモンチェック）、[weedle-v0.3a.md](weedle-v0.3a.md)（カード）、設計は [architecture-v0.3a.md](architecture-v0.3a.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ビードルの登録（照合した説明文・最新の説明・出典 p.19）。間違った登録の検出 | p.6、p.19 | test_special_conditions.py `WeedleRegistrationTest`、test_effects.py |
| どくばり: 相手に 10 → コイン 1 枚 → 「おもて」ならどく。「うら」ならなし。ダメージが 0 でもどく。相手がきぜつしたらコインを投げない。エネルギー不足などは状態も乱数も変えない | p.19、p.309、p.320、p.321、p.323 | `PoisonStingTest` |
| 特殊状態は場のポケモン（`pokemon_id`）が持つ。バトル場だけ | p.322 | `PoisonStateTest`・`ConditionInvariantTest` |
| どくは積み重ならない。自然に回復しない。与えたポケモンが場をはなれても消えない。きずぐすりでは消えない | p.254、p.322 | `test_already_poisoned`・`test_poison_persists_and_accumulates`・`test_source_leaving_play_does_not_cure`・`test_potion_removes_counters_not_the_poison` |
| にげる・ポケモンいれかえでベンチに戻ったら消える（同じ処理）。ダメージ・ついているカード・番号はそのまま。2 回にげて直す（p.311 の例）。もどっても復活しない | p.311、p.322、p.325 | `CureTest` |
| ポケモンチェック: 各番のあとに 1 回（先攻の最初の番も。ワザのあと・番を終えたあと・トレーナーのあと）。番の終わり → ポケモンチェック → 次の番。二重にしない | p.309、p.323 | test_pokemon_check.py `TimingTest`・`ProgressInvariantTest` |
| どくのダメージ: それぞれ 10。両方の場。弱点・抵抗力・プラスパワー・ディフェンダーは関係しない。HP 未満・ちょうど・こえる。きずぐすりのあと。ベンチに戻ったポケモンは受けない | p.321、p.322、p.323 | `PoisonDamageTest` |
| 番の終わりのトラッシュ（プラスパワー・ディフェンダー）はポケモンチェックの前 | p.257、p.309、p.323 | `test_pluspower_is_gone_before_the_check`・`test_defender_expiring_this_turn_is_discarded_first` |
| ポケモンチェックの中のきぜつ: 相手側がサイド（自分の番のあとでも、番のプレイヤーに固定しない）、持ち主が出す、出せなければ負け、最後のサイドで勝ち、ついているカードもトラッシュ、交代のあとで次の番、山札切れ | p.311、p.312、p.323 | `KnockOutInCheckTest` |
| ポケモンチェックの中の決定: 答える人・選べるもの、ほかのコマンドの拒否、状態も乱数も変えない、複製しても同じ、形式 2 以上で書き出せる（形式 1 は拒否） | — | `test_decisions_in_the_check`・`test_copies_during_the_check_give_the_same_result`・`test_formats_during_the_check` |
| 状態の保存: clone・deepcopy・pickle、形式 5、形式 1〜4 は特殊状態を拒否 | — | test_special_conditions.py `StateTest` |
| ビードルを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（8 つの seed）。どくばり 69・どくにした 36・ポケモンチェック 262・どくのダメージ 40・どくできぜつ 13・にげるで解除 22・ポケモンいれかえで解除 1・ポケモンチェックの中で勝敗 5。同じ入力なら同じ結果。乱数はコインだけ。固定値（seed 13）。どくを直さないミラーで両方がどくできぜつして止まる（seed 27）。でたらめな操作（12 の seed） | — | test_weedle_games.py |

### 部分対応

| 項目 | 状況 |
|---|---|
| ポケモンチェックのどくで両方のプレイヤーのポケモンがきぜつする | 原典で決められない（`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`）。片方だけなら処理する。v0.253 から、1 の「指示されたこと」がなく 2 の「どく」だけで両方がきぜつするなら、実装解釈として両方にダメージを与えていっしょにきぜつさせる（サイドの順は番を終えたプレイヤーが選ぶ・勝ち負けは既存の判定・交代は次の番のプレイヤーから。[v0.253](pokemon-check-double-knockout-v0.253.md)） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 両方がどくできぜつする場面（止める） | どくを直す手順の統合テストの 8 局・リポジトリの外の負荷テスト（160 局）では起こらなかった。どくを直さないビードルのミラーでは 400 局中 6 局で起こり、そのうち seed 27 を正式な対戦開始からのテストにした（test_weedle_games.py `NaturalDoubleKnockOutTest`）。勝敗の組み合わせごとの止まり方は、盤面を直接作るテストで確かめた |
| どくのダメージが 10 以外（HP をこえる場合） | 特殊などくは未実装。テスト専用のどくのダメージ 20 で、きぜつの判定だけを確かめた |
| 抵抗力のあるポケモンへのどく | 対応カードに草の抵抗力を持つポケモンがない。テスト専用のカードで確かめた |

### 未実装

- こんらん（状態・付ける効果・こんらんのコイン）は v0.3c、ねむり・マヒ（状態・付ける効果・ワザやにげるの制限・ポケモンチェックの 3・4）は v0.3b で対応した
- ポケモンチェックの 1（「ポケモンチェックで○○する」効果）と、その順番を選ぶ決定
- 特殊などく（ダメージ 20 など）を付ける効果
- 特殊状態を回復するトレーナー、特殊状態を参照するポケモンパワー
- 進化・退化で特殊状態が消えること（v0.4a で進化を実装した。退化は未実装）
- ほかのどくのワザ（キョウのビードル・ニドリーノなど。照合していない）

### 原典未確認・未解決

- UNRESOLVED: ポケモンチェックのどくで両方がきぜつする場合（同時か・交代の順番・サイドの順番を決める人）。特殊などくの重ね方の一部。
- p.19 のビードルの図版はレアリティマークのある版で、第1弾の初版ではない（文面は一致）。
- kyuura に、2000年の「どく」の規定と、ポケモンチェックで両方がきぜつする場合の記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.3b で加えたもの（ねむり・マヒ・ポケモンチェックの 3・4）

対応したカードは、キャタピー（PMCG1-002）の「いとをはく」と、パラス（PMCG2-003）の「ひっかく」「キノコのほうし」です。原典照合・裁定の分類・コード・テストの対応は [sleep-paralysis-v0.3b.md](sleep-paralysis-v0.3b.md)（ねむり・マヒ）、[pokemon-check-v0.3b.md](pokemon-check-v0.3b.md)（ポケモンチェック）、[cards-v0.3b.md](cards-v0.3b.md)（カード）、設計は [architecture-v0.3b.md](architecture-v0.3b.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| キャタピー・パラスの登録（照合した説明文・最新の説明・出典 p.17・p.38）。間違った登録の検出（キノコのほうしを「ダメージ 0」として登録できない） | p.6、p.17、p.38 | test_caterpie_paras.py `RegistrationTest`、test_effects.py |
| いとをはく: 相手に 10 → コイン 1 枚 → 「おもて」ならマヒ。弱点。ダメージが 0 でもマヒ。相手がきぜつしたらコインを投げない。エネルギー不足は状態も乱数も変えない | p.17、p.309、p.320、p.321、p.323 | `StringShotTest` |
| キノコのほうし: ダメージを与えない（ダメージの計算・`damage` のログ・プラスパワーなし）。コインなし。ねむりにする。ひっかく 20 | p.38、p.257、p.320 | `SporeTest` |
| ねむり: ワザを使えない・にげるを宣言できない（コイン・エネルギーのトラッシュの前に拒否。エネルギーの確認より前）。ポケモンいれかえでは入れ替える。エネルギー・ベンチ・トレーナー・番を終えるはできる。二重にならない | p.309、p.311、p.322、p.325 | test_sleep_paralysis.py `SleepTest` |
| ポケモンチェックの 3: 持ち主がコイン 1 枚（どちらの番のあとでも、ねむりにした番の終わりにも）。「おもて」で回復、「うら」で続く。ログ `coin_flip`（`source: "pokemon_check"`）・`sleep_check` | p.322、p.323 | test_pokemon_check_v0_3b.py `CheckStepsTest`、`test_sleep_persists_across_checks_until_heads` |
| マヒ: ワザを使えない・にげるを宣言できない。マヒ状態になった番を持ち、次の持ち主の番の終わりのポケモンチェックで自動的に回復（コインなし）。その番の終わりには回復しない。ワザを使わずに番を終えても回復。持ち主の番にマヒなら 2 つ後の番（番の数 + 1 ではない） | p.309、p.311、p.322、p.323 | test_sleep_paralysis.py `ParalysisTest`、`test_paralysis_only_recovers_on_its_turn_without_a_coin` |
| 重複と上書き: マヒ → ねむり（CONFIRMED）・ねむり → マヒ（SUPPORTED）は置きかわる（`replaced`）。ねむり → ねむり・マヒ → マヒは二重にならない。どく + ねむり・どく + マヒ。置きかえ・回復でどくは残る。ベンチに戻ったらすべて消える | p.311、p.322 | `OverlapTest` |
| ポケモンチェックの順番: 2 どく → きぜつ・サイド・判定・交代 → 3 ねむり → 4 マヒ → 次の番。きぜつしたポケモンのコインは投げない。交代のあとでコイン。勝敗が決まったら 3・4 はしない。二重に行わない | p.311、p.313、p.323 | `PoisonKnockOutAndStepsTest`・`test_the_check_is_done_once` |
| ポケモンチェックの中の決定を待つ間: 不正な操作・決定は状態も乱数も変えない（コインを先に投げない）。複製しても同じコイン。形式 5 で書き出せる | — | `test_rejections_during_the_check_do_not_flip_coins`・`test_copies_during_the_check_give_the_same_coin`・`test_formats_during_the_check` |
| 乱数の順番: ワザのコイン → ポケモンチェックのコイン。ねむりがなければ乱数を使わない | p.309、p.323 | `AttackThenCheckTest`・`test_no_conditions_no_coin` |
| 状態の保存: clone・deepcopy・pickle・乱数の JSON 復元で同じ結果。形式 5 に `sleep`・`paralysis`。形式 1〜4 は拒否。不変条件（型・マヒの番・期限の過ぎたマヒ・ベンチ） | — | test_sleep_paralysis.py `StateTest`・`ConditionInvariantTest`・`AtomicityTest` |
| キャタピー・パラス・ビードルを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（15 局）。ねむり 123・マヒ 72・ワザの拒否 78／70・にげるの拒否 80／70・ねむりの回復 92・継続 136・マヒの回復 68・ポケモンいれかえで解除・ねむり → マヒ 1・どく + ねむり 4・どく + マヒ 2・どくできぜつ 17（うち、ねむり 2・マヒ 2）・ポケモンチェックの中で勝敗 2。同じ入力なら同じ結果。乱数はコインだけ。固定値（seed 6）。v0.3a の未解決が自然に起こる seed 127。でたらめな操作（16 の seed） | — | test_sleep_paralysis_games.py |

### 部分対応

| 項目 | 状況 |
|---|---|
| マヒの再付与 | 回復する番が変わらない場合は処理する（二重にならない）。変わる場合は原典で決められないので `UNRESOLVED_REPARALYSIS_RECOVERY_TURN` |
| ポケモンチェックの 3 | ねむりの対戦ポケモンが 1 匹なら処理する。両方なら原典で決められないので止める（`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 両方の対戦ポケモンがねむり（止める） | 対応カードでは起こらない（ねむりにするワザを使うポケモンはねむりでない。[pokemon-check-v0.3b.md](pokemon-check-v0.3b.md) 4 章）。統合テスト 15 局・負荷テスト 400 局で 0 回。盤面を直接作るテストで確かめた |
| マヒ → ねむりの置きかえ、マヒの再付与 | 対応カードでは起こらない（マヒ状態のポケモンは相手の次の番の前に回復する）。盤面を直接作るテストで確かめた |
| 持ち主の番にマヒ状態になる場合の回復の番 | 対応カードは相手だけをマヒにする。処理を直接呼ぶテストで確かめた |

### 未実装

- こんらん（状態・ワザのコインと自分への 20・にげるのコインと失敗の記録）は v0.3c で対応した
- ポケモンチェックの 1（「ポケモンチェックで○○する」効果）
- 進化・退化で特殊状態が消えること（v0.4a で進化を実装した。退化は未実装）
- 特殊状態を回復するトレーナー、特殊状態を参照するポケモンパワー
- ほかのねむり・マヒのワザ（プリン・カイロス・マチスのコイル・ミニリュウなど。照合していない。v0.28 でプリン・カイロス・タマタマ・スターミー、v0.29 でマチスのコイル・ロケット団のミニリュウ・ロケット団のナゾノクサを加えた）

### 原典未確認・未解決

- UNRESOLVED: 両方の対戦ポケモンがねむりのときのコインの順番。マヒの再付与で回復する番の数え方。v0.3a の未解決（両方がどくできぜつ）は変えていない。
- p.17・p.38 の図版の版（レアリティマークの有無）は画像から読めない（文面は一致。処理に関係しない）。
- kyuura に、特殊状態の重複（p.322）・両方がねむりのコインの順番・マヒの再付与の記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.3c で加えたもの（こんらん）

対応したカードは、ロコン（PMCG1-015）の「あやしいひかり」です。原典照合・裁定の分類・コード・テストの対応は [confusion-v0.3c.md](confusion-v0.3c.md)（こんらん状態）、[confusion-attacks-v0.3c.md](confusion-attacks-v0.3c.md)（ワザ・ロコン）、[retreat-confusion-v0.3c.md](retreat-confusion-v0.3c.md)（にげる）、設計は [architecture-v0.3c.md](architecture-v0.3c.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ロコンの登録（照合した説明文・最新の説明・出典 p.67）。間違った登録の検出 | p.6、p.67 | test_confusion_attacks.py `VulpixRegistrationTest`、test_effects.py |
| あやしいひかり: 相手に 10 → コイン 1 枚 → 「おもて」ならこんらん。弱点。ダメージが 0 でもこんらん。相手がきぜつしたらコインを投げない。エネルギー不足は状態も乱数も変えない | p.67、p.309、p.320、p.321、p.323 | `ConfuseRayTest` |
| こんらん状態: バトル場だけ。自然に回復しない（ポケモンチェックで何もしない）。二重にならない。どくと重複（どちらの順でも）。ねむり・マヒと置きかわる（どちら向きも。どくは残る）。ベンチに戻ったら消え、復活しない。エネルギー・トレーナーは使える | p.309、p.311、p.322、p.323 | test_confusion.py `ConfuseTest`・`OverlapTest`・`PersistenceTest`・`LeavingTheBattleFieldTest` |
| ワザ: 宣言のあとに持ち主がコイン 1 枚（`source: "confusion"`）。「おもて」ならワザの説明どおり（ワザの説明のコインはそのあと）。「うら」ならもとのワザの内容を処理せず、自分に 20（`confusion_damage`）。どちらもワザを使ったことになり番が終わる。登録した 7 種類のワザすべてで確かめた | p.309、p.322、p.323 | test_confusion_attacks.py `ConfusedAttackOrderTest` |
| ワザ: 宣言できない操作（エネルギー不足・ワザの位置・番・未対応のワザ）はコインの前に拒否。ワザの説明の処理が決められない場合（v0.2f の自分の弱点・抵抗力）もコインの前に止める | p.309 | `test_rejected_commands_flip_no_coin`・`test_unresolved_attack_is_stopped_before_the_confusion_coin` |
| 20 ダメージ: 弱点（×2）・抵抗力（−30）は自分のタイプと自分の弱点・抵抗力で見る（テスト専用のカード）。0 以下は 0。相手のタイプ・相手についているカードは関係しない | p.321、p.322 | `ConfusionDamageTest` |
| 自分のきぜつ: HP ちょうど・こえる。サイドは相手が取り、自分が出す。相手が最後のサイドを取れば相手の勝ち。控えがなければ相手の勝ち | p.311、p.323 | `test_knock_out_thresholds`・`test_self_knock_out_gives_the_opponent_a_prize`・`test_self_knock_out_ends_the_game` |
| にげる: エネルギーをトラッシュしてからコイン。「おもて」なら入れ替え（こんらんは消える）。「うら」なら失敗（エネルギーは戻らない、入れ替えない、番は続く）。にげるエネルギー 0・1・2。こんらんでなければコインなし | pp.310〜311 | test_confusion_retreat.py `ConfusedRetreatTest` |
| にげる: 宣言できない操作（控えがいない・エネルギーの数・重複・ついていない・控えでない・番）はエネルギーもコインも使わない | p.310、p.311 | `test_illegal_retreats_are_rejected_before_any_energy_or_coin` |
| 失敗したポケモンは同じ番にもう宣言できない（`RETREAT_ALREADY_FAILED`）。次の番には宣言できる。制限はポケモンごと（ポケモンいれかえで出た別のポケモンは宣言できる）。失敗のあとのポケモンいれかえ | p.311、p.325 | `AfterFailureTest` |
| ポケモンいれかえ: こんらん状態でもコインなしで入れ替え、こんらんは消える | p.325、p.311 | test_confusion.py `test_switch_clears_confusion_without_a_coin` |
| 既存の止める条件（両方がどくできぜつ・両方がねむり）は、こんらんがあっても同じ | p.323 | `test_double_knockout_stop_is_unchanged`・`test_sleep_coin_order_stop_is_unchanged` |
| 状態の保存: 形式 5 に `confusion`、形式 6 に `retreat_failed_turn`。形式 1〜4（こんらん）・1〜5（失敗の記録）は拒否。clone・deepcopy・pickle・乱数の JSON 復元で同じ結果。不変条件（型・ベンチ・記録の番と持ち主・番の終わりのあと・対戦準備） | — | `SerializationTest`・`InvariantTest`、test_confusion_retreat.py `test_serialization_of_the_record` |
| ロコン・ビードル・キャタピー・パラスを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（36 局）。あやしいひかり 272・こんらん 82・ワザのこんらん 成功 14／失敗 20（自分のきぜつ 17）・にげるのこんらん 成功 41／失敗 34・再宣言の拒否 34・プラスパワー／ディフェンダーで止めた 2・どく + こんらん 3・ポケモンいれかえで消えた 5・こんらんが置きかわった 1。止まった対戦 0。でたらめな操作を混ぜる検査（16 局） | — | test_confusion_games.py |

### 部分対応

| 項目 | 状況 |
|---|---|
| こんらん状態のポケモンのワザ | ダメージを変えるカード（プラスパワー・ディフェンダー）がついていなければ処理する。ついていれば原典で決められないので `UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS` |
| 「にげる」に失敗したポケモンの再宣言 | こんらん状態のままなら `RETREAT_ALREADY_FAILED`（CONFIRMED）。こんらんが消えてバトル場に戻ったら原典で決められないので `UNRESOLVED_RETREAT_AFTER_CONFUSION_CLEARED` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 自分のタイプが自分の弱点・抵抗力のタイプのポケモンのこんらんの 20 | 対戦に使えるカードにない。テスト専用のカード（ロコンの記録を写して弱点・抵抗力を炎にしたもの）で確かめた |
| ねむり・マヒがこんらんに置きかわる | 統合テストの 36 局では起こらない（負荷テストでは起こった）。盤面を直接作るテストで確かめた |
| こんらんが消えたあとの再宣言（未解決で止める） | 統合テストの手順では起こらない（負荷テストで 7 回）。盤面からの単体テストで確かめた |

### 未実装

- 進化・退化で特殊状態が消えること・失敗の記録の扱い（v0.4a で進化を実装した。退化は未実装）
- 特殊状態を回復するトレーナー、ワザを失敗させる効果（p.309 の手順 4）、持続する効果
- ワザの説明にコストがあるワザ（こんらんの「うら」でコストを払うかを照合していない）
- ほかのこんらんのワザ（照合していない）

### 原典未確認・未解決

- UNRESOLVED: こんらんの 20 とプラスパワー・ディフェンダー。こんらんが消えたあとの「にげる」の再宣言。ワザの説明のコストとこんらん（対応カードにない）。v0.2f（自分へのワザのダメージの弱点・抵抗力）・v0.2b（ベンチがないときのポケモンいれかえ）・v0.3a・v0.3b の未解決は変えていない。
- p.67 の図版の版（レアリティマークの有無）は画像から読めない（文面は一致。処理に関係しない）。
- kyuura に、こんらんとねむり・マヒの置きかえ・こんらんの 20 とプラスパワー・ディフェンダー・失敗のあとこんらんが消えたポケモンの再宣言・にげるエネルギー 0 のときのコインの記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.3d で確かめたこと（特殊状態の総合検証・未解決の裁定）

カード・ルール・コマンド・状態の形・書き出しの形式は加えていません。設計は [architecture-v0.3d.md](architecture-v0.3d.md)、検証の記録は [special-conditions-audit-v0.3d.md](special-conditions-audit-v0.3d.md)・[unresolved-rulings-v0.3d.md](unresolved-rulings-v0.3d.md)・[effect-preflight-v0.3d.md](effect-preflight-v0.3d.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 8 つの特殊状態（なし・どく・ねむり・どく + ねむり・マヒ・どく + マヒ・こんらん・どく + こんらん）が不変条件を満たし、形式 5・6 で書き出せ、複製で保たれ、形式 1〜4 では `ValueError`。ベンチにはない | p.322 | test_special_conditions_matrix_v0_3d.py `EightStatesTest` |
| ねむり・マヒ・こんらんの 3 × 3 の上書き（どくのあり・なし）。同じなら `already`、違えば前の状態を `replaced` で消してから付ける。どくは残る。マヒの再付与で回復する番が変わる場合は止め、状態は変わらない | p.322 | `OverwriteMatrixTest` |
| 8 つの状態 × ワザ・にげる・ポケモンいれかえ・トレーナー・エネルギー・ベンチに出す・決定を待つ間の操作（コインは「おもて」「うら」） | p.309、pp.310〜311、p.322、p.325 | `AttackMatrixTest`・`RetreatMatrixTest`・`OtherActionsMatrixTest`・`PendingDecisionMatrixTest` |
| 8 つの状態 × ポケモンチェック（どく 10 → ねむりのコイン → マヒの回復、こんらんは何もしない、1 回だけ）、どくのきぜつで特殊状態がなくなりコインを投げない | p.322、p.323 | `PokemonCheckMatrixTest` |
| 自分へのワザのダメージの弱点・抵抗力（自分の弱点で ×2・抵抗力で −30・プラスパワーと弱点の順番）（v0.3d で UNRESOLVED → SUPPORTED） | p.90 の解説、p.321 | test_self_damage.py `SelfWeaknessResistanceTest`、test_confusion_attacks.py `test_self_typed_pikachu_resolves_after_heads` |
| 原典で決められない 5 件の境界（止まる・止まらない・状態と乱数が変わらない） | [unresolved-rulings-v0.3d.md](unresolved-rulings-v0.3d.md) | test_unresolved_rulings_v0_3d.py |
| 受け付けるか・拒否のコードが、コインの結果で変わらない（7 種類の実装 × 112 の盤面 × コイン 8 通り）。マヒの再付与の確認が相手の対戦ポケモンには働かないことの証明。エンジンが `problem` を宣言と乱数の前に聞くこと | p.309、p.322、p.323 | test_effect_preflight_v0_3d.py |
| にげるの失敗の記録が、今の番のログの `retreat_failed` と対応する（不変条件） | p.311 | test_confusion.py `test_retreat_failure_record_needs_the_failure_in_the_log` |
| 4 種類を混ぜた 60 枚のデッキで、正式な対戦開始から勝敗まで（44 局）。どく 123・ねむり 271・マヒ 142・こんらん 68 回、どく + ねむり／マヒ／こんらんの重なり、ワザ・にげるの拒否、こんらんの成功・失敗、ポケモンチェックのきぜつ 52。止まった対戦 0。固定値（Python 3.11〜3.13 で同じ）。でたらめな操作を混ぜる検査（12 局） | — | test_status_games_v0_3d.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 自分のタイプが自分の弱点・抵抗力のタイプのポケモンの、ワザによる自分へのダメージ | 対戦に使えるカードにない。テスト専用のカード（ピカチュウの記録を写して弱点・抵抗力を雷にしたもの）で確かめた |
| ねむり・マヒ・こんらんのあいだの置きかえ | 統合テストの 44 局では起こらない。負荷テスト（400 局）で 11 回。単体テストで確かめた |

### 未実装

- 進化（v0.4 の予定）。準備の調査は [evolution-readiness-v0.4.md](evolution-readiness-v0.4.md)。`EvolvePokemon` は `UNSUPPORTED_ACTION`、進化カードはデッキに入れられない（v0.4a で 1 進化を実装した）
- そのほかは v0.3c と同じ

### 原典未確認・未解決

- UNRESOLVED のまま（調べ直しても決まらない）: こんらんの 20 とプラスパワー・ディフェンダー、失敗のあとこんらんが消えたポケモンの再宣言、ポケモンチェックの両方のどくのきぜつ・両方のねむり、マヒの再付与で回復する番が変わる場合。v0.1・v0.2b の未解決も変わらない。
- 分類を上げたもの: 自分へのワザのダメージの弱点・抵抗力（UNRESOLVED → SUPPORTED）、こんらんの 20 の抵抗力・0 以下（SUPPORTED → CONFIRMED（解説））、こんらんの「うら」でもワザを使ったことになる（SUPPORTED → CONFIRMED）。[unresolved-rulings-v0.3d.md](unresolved-rulings-v0.3d.md) 6・7 章。
- kyuura に、p.90・p.207・p.238 の解説の記述、こんらんの未解決 2 件、進化したポケモンが「別のポケモン」であることの記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.4a で加えたもの（進化: たねポケモン → 1 進化ポケモン）

対応したカードは、パラセクト（PMCG2-010。パラスから進化。p.39）とジュゴン（PMCG1-030。パウワウから進化。p.102）です。原典照合・裁定の分類・コード・テストの対応は [evolution-rules-v0.4a.md](evolution-rules-v0.4a.md)（ルール）、[evolution-cards-v0.4a.md](evolution-cards-v0.4a.md)（カード）、[evolution-state-v0.4a.md](evolution-state-v0.4a.md)（状態）、設計は [architecture-v0.4a.md](architecture-v0.4a.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| パラセクト・ジュゴンの登録（照合した説明文・最新の説明・出典 p.39・p.102）。2 進化・登録のない 1 進化はデッキに入らない | p.39、p.102、p.316 | test_evolution_v0_4a.py `EvolutionCardsTest` |
| `EvolvePokemon`: 手札の 1 進化カードを、「○○から進化」の名前の自分の場のポケモン（バトル場・ベンチ）に重ねる。1 回の番に複数 | p.309、p.310、p.324 | `EvolveTest` |
| 進化できない場合: おたがいの最初の番、今の番に場に出したポケモン、今の番に進化したポケモン、名前の違うポケモン、相手のポケモン、手札にないカード、進化カードでないカード、決定を待つ間、終わった・止めた対戦。どれも状態も乱数も変えない | p.310 | `EvolveTest`・`EvolutionAtomicityTest` |
| 進化カードは手札からバトル場・ベンチに直接出せない（対戦準備でも） | p.308、p.309 | `test_evolution_cards_cannot_be_played_as_basic_pokemon` |
| 受け継ぐもの: ダメージカウンター・エネルギー（uid と順番）・場のポケモンの番号・場に出た番。HP・ワザ・にげるはいちばん上のカード | p.310 | `InheritanceTest`・`EvolvedPokemonTest` |
| ついているプラスパワー・ディフェンダーはついたまま、効果も有効期限も変わらない（SUPPORTED） | p.257、p.310、p.321、p.322 | `test_pluspower_stays_attached_and_works`・`test_defender_stays_attached_until_the_next_opponent_turn` |
| 8 つの特殊状態のどれから進化しても、特殊状態はすべて消える（ログ `special_conditions_removed`、`reason: "evolve"`）。ダメージは消えない | p.310、p.322 | `SpecialConditionsTest` |
| こんらんで「にげる」に失敗したポケモンが進化したら、記録が消え、「にげる」を宣言できる（SUPPORTED。ベンチで進化してから戻っても同じ）。進化しないで戻った場合は未解決のまま | p.310、p.311、p.322 | `RetreatFailureTest` |
| 進化したポケモンのきぜつ（ワザ・こんらん・どく）: 重なったカード・エネルギー・トレーナーをすべてトラッシュ。サイドは 1 枚。最後のポケモンなら勝敗が決まる | p.313、p.319、p.323 | `EvolvedKnockOutTest`、`test_confused_evolved_pokemon` |
| 状態の保存: 形式 7（重なり・場に出た番・進化した番）。形式 1〜6 は進化したポケモンがいれば `ValueError`。進化していない状態は形式 1〜6 で v0.3d と同じ。clone・deepcopy・pickle | — | `StackAndSerializationTest` |
| 不変条件: 重なったカードの保存則・重なりの形・場に出た番・進化した番・進化のあとの特殊状態と失敗の記録 | p.310、p.319、p.324 | `EvolutionInvariantTest` |
| パラス・パラセクト・パウワウ・ジュゴンを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（40 局）。進化 230（バトル場 47・ベンチ 183）、拒否 113（最初の番 28・今の番に出した 85）、特殊状態からの進化 9、ダメージのあるポケモンの進化 31、ついているトレーナーのあるポケモンの進化 4、進化したポケモンのワザ 197、進化したポケモンのきぜつ 62。でたらめな進化を混ぜる検査（12 局） | — | test_evolution_games_v0_4a.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 今の番に進化したポケモンの 2 回目の進化（`EVOLVED_THIS_TURN`） | 対応カードに 2 進化がないので、テスト専用のカード（パラセクトから進化）で確かめた（v0.4c 注: 実在のカード（ビードル → コクーン → スピアー）で、単体テストと自然な対戦（40 局で 51 回）で確かめた。[v0.4c の章](#v04c-で加えたもの2-進化とスピアー)） |
| 進化したあとの HP がダメージ以下になる場合（`UNRESOLVED_EVOLUTION_HP`） | 対応カードでは起こらない。HP 30 にしたテスト専用のパラセクトで確かめた |
| こんらんで「にげる」に失敗したポケモンの進化 | 総合テストの 40 局では起こらない（負荷テストの 400 局で 1 回）。盤面からの単体テストで確かめた |

### 未実装

- 2 進化・退化・ベイビィポケモンの進化、進化に関わるポケモンパワー・トレーナー、持続する効果・マーカー（進化の手順 3〜5 で消すもの・起こること）（v0.4b 注: ワザによる持続する効果と、進化での解除は v0.4b で実装した。[v0.4b の章](#v04b-で加えたものワザによる持続する効果とかたまる)）
- 同じ名前の別のカード（パラセクト LV.29・ジュゴン LV.24 など）、ほかの 1 進化ポケモン（トランセル・コクーン・ライチュウなど。効果が未実装）（v0.4b 注: トランセル・コクーンは v0.4b で対応した）

### 原典未確認・未解決

- UNRESOLVED（v0.4a で加えた）: 進化したあとの HP がダメージ以下になる場合。
- UNRESOLVED のまま: こんらんで「にげる」に失敗したあと、進化しないでベンチに戻り（こんらんが消え）同じ番にバトル場に戻ったポケモンの「にげる」。v0.3d までのほかの未解決も変わらない。
- 実装上の仮定: 場のポケモンの番号は進化しても変えない。`EvolvePokemon.target` は場のポケモンの番号。v0.1 からのコマンドで場のポケモンを指す uid は、いちばん上のカードの uid だけ。
- kyuura に、進化したポケモンが「別のポケモン」であること・ついているトレーナーと持続する効果の区別・失敗したポケモンの進化・HP がダメージ以下になる進化の記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)）。

## v0.4b で加えたもの（ワザによる持続する効果と「かたまる」）

対応したカードは、トランセル（PMCG1-003。キャタピーから進化。p.18）とコクーン（PMCG1-009。ビードルから進化。p.21）です。ワザによる持続する効果は、場のポケモンの `persistent_effects` に持ち、特殊状態・ついているトレーナーとは別に扱います。原典照合・裁定の分類・コード・テストの対応は [persistent-effects-v0.4b.md](persistent-effects-v0.4b.md)（持続する効果）、[harden-v0.4b.md](harden-v0.4b.md)（カード・かたまる）、[persistent-damage-v0.4b.md](persistent-damage-v0.4b.md)（ダメージ計算）、設計は [architecture-v0.4b.md](architecture-v0.4b.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| トランセル・コクーンの登録（かたまる・しびれごな・どくのこな。カードごとに照合した印刷の文面・最新の説明・出典 p.18・p.21） | p.18、p.21 | test_harden_v0_4b.py `HardenRegistrationTest`、test_effects.py |
| かたまる: コイン 1 枚。「おもて」なら次の相手の番に「ダメージを受けない」状態（持続する効果）を自分に与える。「うら」なら何もしない。どちらもワザを使ったことになり番は終わる。ねむり・マヒ・エネルギー不足はコインの前に拒否。こんらんならこんらんのコインが先（「うら」なら「かたまる」のコインは投げない） | 最新の説明、p.236、p.309、p.322 | `HardenTest` |
| 「ダメージを受けない」状態: そのポケモンへのダメージの要素は無効（計算しない。ログ `damage_prevented`）。10・20・30（弱点で 60）・50・抵抗力・プラスパワー・ディフェンダーのどれでも。ほかのポケモンへのダメージ（でんげきの自分への 10）は有効 | p.321 | `DamagePreventionTest` |
| ダメージ以外の効果は受ける: どく・マヒ・こんらん・ねむり。効果のコインは省かない（ダメージで相手がきぜつしないので、v0.3a 以降の「きぜつしたらコインを投げない」にも当たらない） | 最新の説明、p.321、p.44 | `AdditionalEffectsTest` |
| ポケモンチェックのどくのダメージは受ける（どちらの番でもない）。どくでのきぜつで効果も消える | p.323、p.236、p.322 | `PokemonCheckTest` |
| 期限: 効果を与えた番・ポケモンチェックでははたらかず、次の相手の番の間はたらき、その番の終わり（ポケモンチェックの前）に 1 回だけ消える。はたらく番に勝敗が決まったら、終わった状態に残る | p.236、p.18（ワザ解説）、p.323 | `ExpiryTest` |
| 状態の保存: 形式 8（`persistent_effects`）。形式 1〜7 は効果があると `ValueError`。効果のない状態は形式 1〜7 で v0.4a と同じ。clone・deepcopy・pickle | — | `SerializationTest` |
| 不変条件: 型・発生源・番・期限・置き場所（バトル場だけ）・重複・ログとの対応（消したあと・進化・ベンチに戻ったあとに残らない） | p.311、p.322、p.323 | `PersistentEffectInvariantTest` |
| 不正な操作・原典で決められない操作は、効果も乱数も変えない。決定を待つ間はほかの操作を受け付けない | — | `AtomicityTest` |
| キャタピー → トランセル、ビードル → コクーンの進化（v0.4a の規定のまま）。進化した番に「かたまる」。進化したポケモンのきぜつで下のカードもトラッシュ、サイド 1 枚 | p.309、p.310、p.313、p.323 | `EvolutionWithHardenTest` |
| トランセル・コクーン・キャタピー・ビードルとドードー・ロコン・パラス・ピカチュウを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（40 局）。進化 239、かたまる 392（「おもて」195・「うら」184・こんらんで 13）、ダメージの無効 103、無効のあとのどく 14・マヒ 19・こんらん 13、期限切れ 191、どくのきぜつでの消滅 1、進化したポケモンのきぜつ 59。でたらめな操作を混ぜる検査（12 局） | — | test_harden_games_v0_4b.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| ベンチに戻る（にげる・ポケモンいれかえ）・進化での効果の解除。こんらんで失敗した「にげる」では消えない。戻っても復活しない | 「かたまる」の効果は相手の番だけにあり、そのあいだ持ち主は動かないので、自然な対戦では起こらない。盤面を直接作った単体テストで確かめた（`RemovalTest`） |
| 自分へのダメージ・こんらんの 20 でのきぜつによる消滅 | 同じ（効果を与えた番に、そのポケモンが行動する盤面を作った） |
| 相手の番の、ワザ以外のダメージ（トレーナー・特殊能力）も受けない（p.236） | 対応カードに、ワザ以外でダメージを与えるものがない |

### 未実装

- 相手のポケモンに与える持続する効果（「すなかけ」「からまるいと」など）、カウンター・マーカーをのせるタイプ、「効果を受けない」状態（p.321）、持続する効果を消すカード、退化での解除
- 2 進化（バタフリー・スピアー）。ほかの 1 進化ポケモン（ライチュウなど。効果が未実装）（v0.4c 注: スピアーは v0.4c で対応した。バタフリーは未実装）

### 原典未確認・未解決

- UNRESOLVED（v0.4b で加えた）: 「ダメージを受けない」状態のポケモンに、コインでダメージの量を決める要素だけのワザを使うときのコイン（`UNRESOLVED_PREVENTED_COIN_DAMAGE`）。
- v0.4a までの未解決（`UNRESOLVED_EVOLUTION_HP`・`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`・`UNRESOLVED_RETREAT_AFTER_CONFUSION_CLEARED`・`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`・`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`・`UNRESOLVED_REPARALYSIS_RECOVERY_TURN`・切り直しの補償・きずぐすり・ポケモンいれかえ）は変えていない。
- 実装上の仮定: 「次の相手の番」は効果を与えた番の番号 + 1（番は交互に進む）。期限切れは番の終わりのうち、ついているトレーナーのトラッシュのあと・`turn_end` の前。「ダメージを受けない」状態のダメージの要素は計算しない（防いだ量はログにない）。
- kyuura に、「かたまる」の印刷の文面と最新の説明を区別した記録と、持続する効果の規定（ベンチ・場をはなれる・復活しない・重複・ポケモンチェック）の記録がない（[ルールの仕様 6章の「kyuura の記録との違い」](rules-2000-02-14.md#kyuura-の記録との違い報告事項)・[data-provenance.md](data-provenance.md)）。

## v0.4c で加えたもの（2 進化とスピアー）

対応したカードは、スピアー（PMCG1-012。コクーンから進化する 2 進化。p.21）です。たね・1 進化・2 進化の 3 枚で構成される 1 匹のポケモンを、v0.4a の `EvolvePokemon`・`evolution_stack` と v0.4b の持続する効果の上で扱います（状態の項目・コマンド・段階・ワザの実装・書き出しの形式は増やしていない）。原典照合・裁定の分類・コード・テストの対応は [stage2-evolution-v0.4c.md](stage2-evolution-v0.4c.md)（ルール）、[beedrill-v0.4c.md](beedrill-v0.4c.md)（カード）、[stage2-state-v0.4c.md](stage2-state-v0.4c.md)（状態）、設計は [architecture-v0.4c.md](architecture-v0.4c.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| スピアーの登録（ダブルニードル `CoinFlipDamage(coins=2, damage_per_heads=30)`・どくばり `PoisonOnHeads`。照合した印刷の文面・最新の説明・出典 p.21）。ビードルのどくばりとは別に、スピアーのカード id で登録。2 進化の段階だけでは対応にしない（フシギバナは未対応のまま） | p.21、p.316 | test_stage2_v0_4c.py `BeedrillCardTest`、test_effects.py |
| `EvolvePokemon` で 1 進化ポケモン → 2 進化ポケモン（同じコマンド）。バトル場・ベンチ。1 回の番に複数のポケモン | p.309、p.310、p.316、p.319、p.324 | `Stage2EvolveTest` |
| 同じ番に 1 進化したポケモンは 2 進化できない（`EVOLVED_THIS_TURN`）。次の自分の番にはできる。制限は 1 匹ごと | p.310 | `test_weedle_kakuna_beedrill_over_two_turns`・`test_bench_and_several_pokemon_in_one_turn` |
| 進化できない場合: たね → 2 進化（`EVOLUTION_NAME_MISMATCH`）、名前の違う 1 進化・2 進化、最初の番、今の番に出したポケモン、相手のポケモン、未対応の 2 進化（`UNSUPPORTED_EVOLUTION`）、決定を待つ間、終わった・止めた対戦。2 進化カードは場に直接出せない。どれも手札・重なり・特殊状態・持続する効果・乱数・ログを変えない | p.308、p.309、p.310、p.324 | `Stage2EvolveTest`・`AtomicityTest` |
| 3 枚の重なり（下から ビードル・コクーン、いちばん上がスピアー）・`cards()`・場のポケモンの番号・カードの定義の切り替え（HP・弱点・抵抗力・にげる 0・ワザ）。下のカードのワザは使えない | p.310、p.313、p.319 | `ThreeCardStructureTest` |
| 受け継ぐもの: ダメージ・エネルギー・プラスパワー・ディフェンダー（効果と有効期限）・場に出た番。HP が同じ（80 → 80）でも進化できる | p.310 | `InheritanceTest`・`test_same_hp_evolution_and_the_unresolved_hp_case` |
| 8 つの特殊状態のどれから 2 進化しても、特殊状態はすべて消える（ダメージは消えない。どくのダメージもない）。進化したあとで受けた特殊状態は不変条件で拒否しない | p.310、p.322 | `SpecialConditionsTest` |
| にげるの失敗の記録は 2 進化でも消える（SUPPORTED）。進化しないで戻った場合は未解決のまま | p.310、p.311、p.322 | `RetreatFailureTest` |
| ダブルニードル: コイン 2 枚、「おもて」の数 × 30（0・30・60。0 はワザの失敗ではない）、弱点・抵抗力・プラスパワー・ディフェンダー・きぜつ・サイド、こんらんならこんらんのコインが先、同じ seed・複製・pickle で同じ結果 | p.21、p.309、p.320、p.321 | `TwineedleTest` |
| どくばり: 40 → コイン → 「おもて」ならどく。必要なエネルギー草 3、相手がきぜつしたらコインなし、二重のどくにならない、ポケモンチェックのどくでのきぜつ | p.21、p.309、p.322、p.323 | `PoisonStingTest` |
| 「かたまる」の相手: ダブルニードルは `UNRESOLVED_PREVENTED_COIN_DAMAGE`（コインの前。こんらんのコインも投げない）、効果が消えれば使える。どくばりはダメージが無効・コインとどくは有効 | p.321 | `PreventedTargetTest`、test_effect_preflight_v0_3d.py `CoinIndependenceTest` |
| 2 進化ポケモンのきぜつ（相手のワザ・こんらん・どく・自分へのダメージ・相手のスピアーのワザ）: 3 枚・エネルギー・ついているトレーナーをすべてトラッシュ。持続する効果はトラッシュに置かない。サイドは 1 枚。交代・勝敗 | p.313、p.319、p.323 | `Stage2KnockOutTest` |
| 不変条件: 3 枚まで・下から順の段階・すべての隣り合う 2 枚の名前・重複・保存則・番号・2 進化の前の 1 進化の番・ログ `evolve` との対応 | p.310、p.319、p.324 | `Stage2InvariantTest`、test_stage2_games_v0_4c.py `test_log_must_cover_every_evolution` |
| 状態の保存: 形式 7・8 のまま（重なりが 2 つ）。形式 1〜6 は `ValueError`。clone・deepcopy・pickle | — | `test_serialization_keeps_format_8`・`test_copies_are_independent` |
| ビードル・コクーン・スピアーを入れた 60 枚のデッキで、正式な対戦開始から勝敗まで（40 局）。2 進化 79（バトル場 31・ベンチ 48）、同じ番の再進化の拒否 51、ダブルニードル 71、どくばり 55（どく 14）、ダブルニードルの未解決 5、スピアーのきぜつ 24（3 枚のトラッシュ 24）。でたらめな操作を混ぜる検査（12 局） | — | test_stage2_games_v0_4c.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 持続する効果（「かたまる」）を受けたコクーンの 2 進化での解除 | 効果は相手の番だけにはたらくので、自然な対戦では起こらない。盤面を直接作った単体テストで確かめた（`PersistentEffectsTest`） |
| 名前は合うが段階が合わない組み合わせ（`EVOLUTION_STAGE_MISMATCH`） | 実在のカードの組では名前の確認が先に拒否する。テスト専用のカードで確かめた |
| ワザによる自分へのダメージでの 2 進化ポケモンのきぜつ | 対応カードに自分へのダメージのワザを持つ 2 進化はない。テスト専用のカードで確かめた |
| 草の抵抗力を持つ相手へのダブルニードル | 対応カードに草の抵抗力を持つものはない。テスト専用のカードで確かめた |
| 進化した番に自分のポケモンが特殊状態になる | 対応カードにない。どくにする処理を直接呼んで確かめた |

### 未実装

- バタフリー（PMCG2-007。ふきとばし・メガドレイン）。写しにも入れていない（[architecture-v0.4c.md](architecture-v0.4c.md) 14 章に v0.4d の準備）（v0.4d 注: v0.4d で対応した。[v0.4d の章](#v04d-で加えたもの相手の強制交代与えたダメージによる回復バタフリー)）
- 退化、ベイビィポケモン、進化を助ける・妨げるトレーナーとポケモンパワー（フシギバナなど）

### 原典未確認・未解決

- 2 進化で新しく決められなくなった事項はない。v0.4b までの未解決（`UNRESOLVED_PREVENTED_COIN_DAMAGE`・`UNRESOLVED_EVOLUTION_HP`・`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`・`UNRESOLVED_RETREAT_AFTER_CONFUSION_CLEARED`・`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`・`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`・`UNRESOLVED_REPARALYSIS_RECOVERY_TURN`・切り直しの補償・きずぐすり・ポケモンいれかえ・特殊などく・サドン・デスの延長戦）は変えていない。`UNRESOLVED_PREVENTED_COIN_DAMAGE` はダブルニードルにも当てはまる。
- 実装上の仮定: 場のポケモンの番号は 2 進化しても変えない。1 進化した番は状態に持たず、不変条件はログ `evolve` と照らす（盤面を直接作ったテストでは、作った重なりのログがないので状態だけの必要条件まで）。段階の不一致を `EVOLUTION_STAGE_MISMATCH` にした。
- kyuura に、2 進化に固有の記録（3 枚の構成・同じ番の 1 進化 → 2 進化）と、ダブルニードルの印刷の文面と最新の説明を区別した記録がない（[data-provenance.md](data-provenance.md)・[stage2-evolution-v0.4c.md](stage2-evolution-v0.4c.md) 5 章）。

## v0.4d で加えたもの（相手の強制交代・与えたダメージによる回復・バタフリー）

対応したカードは、バタフリー（PMCG2-007。トランセルから進化する 2 進化。p.19）です。ワザの途中で相手プレイヤーの決定（`forced_switch`）を待ち、答えのあとで同じワザの続きを処理する（v0.2a のワザの途中の決定を、相手が決定する形で初めて製品のカードで使った）ことと、ワザのダメージの要素の結果（`DamageResult`）を後の要素に渡すことを加えました（コマンド・段階・状態の項目・書き出しの形式は増やしていない）。原典照合・裁定の分類・コード・テストの対応は [forced-switch-v0.4d.md](forced-switch-v0.4d.md)（ふきとばし）、[damage-drain-v0.4d.md](damage-drain-v0.4d.md)（メガドレイン）、[butterfree-v0.4d.md](butterfree-v0.4d.md)（カード）、設計は [architecture-v0.4d.md](architecture-v0.4d.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| バタフリーの登録（ふきとばし `DamageAndForceSwitch`・メガドレイン `DamageAndDrain`。照合した印刷の文面・最新の説明・出典 p.19）。2 つのワザがどちらも登録されているときだけ対応 | p.19 | test_butterfree_v0_4d.py `ButterfreeCardTest`、test_effects.py |
| キャタピー → トランセル → バタフリー（v0.4c の 2 進化の処理のまま）。同じ番の再進化・たね → 2 進化・最初の番は拒否。3 枚の重なり・受け継ぐもの・消えるもの・きぜつで 3 枚とサイド 1 枚 | p.310、p.313、p.319、p.323 | `ButterfreeEvolutionTest`・`ButterfreeKnockOutTest` |
| ふきとばし: 20 → 相手の決定（決定するのは相手、番のプレイヤーは変えない、選べるものは相手のベンチのポケモンの番号）→ 入れ替え → ワザのあとの処理（1 回だけ） | p.19、p.89、p.213、p.309 | test_forced_switch_v0_4d.py `WhirlwindFlowTest` |
| 控え 0 匹（入れ替えない・決定なし）・1 匹（決定を出す）・2 匹以上（どれでも選べる） | p.19 | 同上 |
| 誤った答え（ワザを使ったプレイヤー・ない番号・相手のバトル場・自分のベンチ・古い番号・複数・重複・空・決定なし）と、決定を待つ間のほかの操作の拒否。状態・決定・乱数・ログを変えない | p.309 | `InvalidAnswerTest`、test_butterfree_games_v0_4d.py `RandomCommandsWithButterfreeTest` |
| 20 で相手がきぜつするなら入れ替えない（SUPPORTED）。サイド・交代・勝ち（控えなし・最後のサイド） | p.309、p.323、p.89、p.213 | `KnockOutTest` |
| 強制交代: 番号・ダメージ・エネルギー・ついているトレーナー（有効期限も）・重なり・場に出た番・進化した番は変わらない。特殊状態（4 種類と組み合わせ）・持続する効果は消える（理由 `forced_switch`）。にげるエネルギー・こんらんのコインはない。にげるの失敗の記録は付かない | p.311、p.322、p.325 | `InheritanceTest` |
| 「ダメージを受けない」相手・最終ダメージ 0 の相手も入れ替える | p.321 | `test_persistent_effect_is_removed`・`test_zero_damage_still_switches` |
| `DamageResult`: 受けたポケモン・防いだか・最終ダメージ（防いだら None）・きぜつするか。ログ・ダメージの値は v0.4c と同じ | p.319、p.321 | test_damage_drain_v0_4d.py `DamageResultTest` |
| メガドレイン: 与えた最終ダメージ（弱点・抵抗力・プラスパワー・ディフェンダーのあと。HP で上限を付けない）の半分を 10 単位に切り上げ、バタフリーから、のっている数までとりのぞく。与えなかった（0・防いだ）ら回復しない | p.19、p.319、p.320、p.321 | `MegaDrainTest` |
| こんらん状態のバタフリー: 「おもて」ならワザを処理、「うら」なら入れ替え・ダメージ・回復なし（自分に 20） | p.309 | `ConfusedButterfreeTest`・`ConfusedMegaDrainTest` |
| 不変条件: ワザの決定の共通の確認（番のプレイヤー・バトル場のポケモン・カード id・今の番のワザのログ）と、ふきとばしの決定の形（`decision_problems`）。持続する効果のログとの対応に `forced_switch` | — | `PendingDecisionStateTest.test_invariants_reject_broken_decisions` |
| 決定を待つ状態の clone・deepcopy・pickle（写しで同じ答え → 同じ結果）。書き出しは形式 8 のまま（形式 1 は `ValueError`） | — | `PendingDecisionStateTest`・`ButterfreeCopyTest` |
| 正式な対戦開始から 40 局: バタフリーへの進化 72、ふきとばし 133（相手の選択 82、控えなし 11、きぜつ 38、特殊状態の解除 4、持続する効果の解除 6）、メガドレイン 39（回復 32、0 個 7）、バタフリーのきぜつ 20（どれも 3 枚） | — | test_butterfree_games_v0_4d.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 「ダメージを受けない」状態の相手へのメガドレイン（回復しない） | 自然な対戦 40 局では起こらなかった。盤面を直接作ったテストで確かめた（`test_prevented_damage_no_heal`） |
| 最終ダメージ 0 のメガドレイン（抵抗力 草 −30 とディフェンダー） | 対応カードに草の抵抗力を持つものはない。テスト専用のカードで確かめた（`test_no_damage_dealt_no_heal`・`test_dealt_damage_table`） |
| こんらんで「にげる」に失敗したバタフリーのふきとばし（バタフリーの記録はそのまま、番の終わりに消える） | 盤面を直接作ったテストで確かめた（`test_retreat_failure_record_is_not_touched`） |

### 未実装

- ほかの「相手の強制交代」「与えたダメージによる回復」のワザを持つカード（同じ実装で登録できるかは、カードごとに照合してから）
- 控えポケモンへのダメージ（p.320 の (2)・(4)）、退化、ベイビィポケモン、ポケモンパワー、特殊エネルギー、スタジアム

### 原典未確認・未解決

- v0.4d で新しく決められなくなった事項はない（[forced-switch-v0.4d.md](forced-switch-v0.4d.md) 9 章・[damage-drain-v0.4d.md](damage-drain-v0.4d.md) 8 章）。v0.4c までの未解決（`UNRESOLVED_PREVENTED_COIN_DAMAGE`・`UNRESOLVED_EVOLUTION_HP`・`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`・`UNRESOLVED_RETREAT_AFTER_CONFUSION_CLEARED`・`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`・`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`・`UNRESOLVED_REPARALYSIS_RECOVERY_TURN`・切り直しの補償・きずぐすりの 2 つ・`UNRESOLVED_SWITCH_WITHOUT_BENCH`・特殊などく・サドン・デスの延長戦）は変えていない。
- SUPPORTED（原典から導いた）: ふきとばしの 20 で相手がきぜつするなら入れ替えない、「ダメージを受けない」相手へのメガドレインは回復しない、メガドレインで相手がきぜつしても回復する。
- 実装上の仮定: 控えが 1 匹でもふきとばしの決定を出す。ベンチにもどったポケモンは選ばれた控えの位置に入る。ワザの効果による相手の入れ替えのログは `forced_switch`。
- kyuura に、バタフリーの 2 つのワザの印刷の文面と最新の説明を区別した記録と、ワザの効果による相手の入れ替え・「与えたダメージ」の記録がない（[data-provenance.md](data-provenance.md)・[butterfree-v0.4d.md](butterfree-v0.4d.md) 5 章）。

## v0.4e で確かめたこと（v0.4a〜v0.4d の総合監査）

カード・ルール・コマンド・段階・状態の項目・書き出しの形式（形式 1〜8 のまま）・ログの形・効果の登録表は変えていません。受け付ける操作・拒否のコード・状態・ログ・乱数は v0.4d（`4bd97bf`）と同じです（[compatibility-v0.4e.md](compatibility-v0.4e.md)）。監査の記録は [integration-audit-v0.4e.md](integration-audit-v0.4e.md)、設計の変更は [architecture-v0.4e.md](architecture-v0.4e.md) にあります。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 進化（6 系統）× 特殊状態 8 通り × ついているカード（プラスパワー・ディフェンダー・両方・2 枚）× にげるの失敗の記録 × 持続する効果（作成可能）。ログの順番・乱数・書き出し | p.309、p.310、p.322、p.323 | test_combined_state_v0_4e.py `EvolutionCombinationTest` |
| にげる・ポケモンいれかえ・ふきとばし・きぜつ × 段階 × 特殊状態 8 通り × 持続する効果 × ついているカード × 控えの数。ディフェンダーはベンチでも有効期限にトラッシュ、持続する効果は二度消えない | p.311、p.313、p.322、p.323、p.325、p.19、p.213 | `ExitPathCombinationTest`・`ForcedSwitchCombinationTest`・`PoisonKnockOutWithPersistentEffectTest` |
| `DamageResult` の表（自分へ・抵抗力で 0・ディフェンダーで負・ちょうど HP・超える・防いだ）、メガドレインの表（与えたダメージ 11 通り × のっているダメージ 6 通り） | p.19、p.257、p.319〜p.321 | test_damage_result_audit_v0_4e.py |
| 段階ごとに決定する人が変わる 2 段階の決定（テスト専用の効果）、決定を待つ間の操作、すべての決定の種類での複製、v0.1 の答えのコマンド | p.309、p.312、p.313、p.323 | test_decision_integrity_v0_4e.py |
| 原典で決められない 11 件の止まる場合・隣の止まらない場合・拒否と HALTED の区別 | [unresolved-audit-v0.4e.md](unresolved-audit-v0.4e.md) | test_unresolved_boundaries_v0_4e.py |
| 不変条件（v0.4e で強めた）: トレーナーの決定の形（`TrainerEffect.decision_problems`）、サイド・交代の決定の再開先と選ぶ数、サイドを取る「だれが何枚」（きぜつから）、両方が出すときの順番、番の番号と番の始まりのログ。壊した状態の検出（12.7 の 10 種類）と、正しい状態を拒否しないこと | p.254、p.257、p.309、p.312、p.313、p.323〜p.325 | test_state_corruption_v0_4e.py |
| すべての対応カードの 48 局（正式な開始から）。ログだけから組み立て直した場のポケモンのダメージ・エネルギー・トラッシュ・サイドが状態と同じ。書き出しの形式 1〜8 は表せる状態だけを書き出し、形式 8 から後の項目を除いたものと同じ | — | test_combined_games_v0_4e.py（tests/log_audit.py） |
| 前の版（v0.4d）の参照データとの比較（4 局・約 480 手）、比べる道具のセルフテスト | — | test_cross_version_compatibility.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 前の版との大きな比較（8 組・50 局・11,377 手。食い違い 0） | ふだんのテストでは走らせない。`python3 tools/compare_engine_versions.py --base 4bd97bf`（[compatibility-v0.4e.md](compatibility-v0.4e.md)） |
| 大規模なストレス実行（800 局・受け付けた 108,543 手。内部の誤り 0） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py`（小さな実行（8 局）はテストに含む） |
| 持続する効果を受けているポケモンの進化・にげる・ポケモンいれかえ、相手のマヒを強制交代で消す | 今の対応カードでは対戦で起こらない（作成可能）。盤面を直接作ったテストで確かめた（[interaction-matrix-v0.4e.md](interaction-matrix-v0.4e.md)） |

### 未実装

- v0.4d と同じ。ポケモンパワー（`UsePokemonPower` は `UNSUPPORTED_ACTION`）の基盤は先行して実装していない（[v0.5-readiness.md](v0.5-readiness.md)）

### 原典未確認・未解決

- 分類・処理の順番は変えていない（原典に新しい根拠がない）。11 件の `UNRESOLVED_…` は v0.4d と同じ範囲で止める（[unresolved-audit-v0.4e.md](unresolved-audit-v0.4e.md)）。
- 実装上の仮定（v0.4e で加えた不変条件の前提）: 同時のきぜつで両方がサイドを取る順番は確かめない（p.325 で番のプレイヤーが選べる。エンジンは番のプレイヤーからに正規化している）。
- 2000.02.14版のポケモンパワーの一般の規定は、原典で確かめていない（kyuura の記録も第4版の冊子だけ。[v0.5-readiness.md](v0.5-readiness.md) B1）。

## v0.5 で加えたもの（ポケモンパワーとフシギバナ）

ポケモンパワー（2000.02.14 版の用語では「特殊能力」）の基盤と、フシギバナの「エナジートランス」、進化元のフシギダネ・フシギソウを加えました（[アーキテクチャ](architecture-v0.5.md)）。一般の規定の照合は [pokemon-powers-v0.5.md](pokemon-powers-v0.5.md)、カードの照合は [venusaur-v0.5.md](venusaur-v0.5.md)・[bulbasaur-line-v0.5.md](bulbasaur-line-v0.5.md)、処理は [energy-transfer-v0.5.md](energy-transfer-v0.5.md)、確かめた結果は [v0.5-verification.md](v0.5-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ポケモンパワーの登録表（`PowerKey`・`PowerEntry`・`PowerEffect`）。登録して、データ（名前・印刷の文面・種類）と合うパワーだけを使える。パワーを持つカードは、すべてのパワーとワザが使えるときだけデッキに入る。ワザとは別の仕組み | CLAUDE.md、p.311・p.323 | test_pokemon_powers_v0_5.py `PowerRegistryTest`、test_cards.py |
| `UsePokemonPower(player, pokemon, power, energy, source, target)`。場のポケモンの番号で指す。v0.4e までの 2 つの項目の形も読める | p.311 | `CommandFormTest`、test_compat_v0_1.py |
| 使う前の共通の確認（番のプレイヤーの `Phase.MAIN`・自分の場のポケモン・いちばん上のカードの特殊能力・登録）。決定を待つ間・ワザのあと・相手の番は不可。拒否で状態・乱数・ログが変わらない | p.309〜p.311、p.323 | `CommonChecksTest`、test_state_integrity.py |
| 使っても番は終わらない。何度でも使え、回数を数えない。ベンチのポケモンも使える。エネルギーがなくても使える。複数のポケモンが使える | p.311、p.323 | `TurnContinuesTest`、test_venusaur_v0_5.py |
| 進化したら、進化前のカードの特殊能力は使えない（いちばん上のカードで決める） | p.310 | `test_pre_evolution_power_cannot_be_used` |
| エナジートランス: 自分の場のポケモンについている「草」の基本エネルギーカード 1 枚を、自分の場の別のポケモンにつけかえる（同じ uid）。フシギバナ自身を移動元・移動先にできる | p.16、p.323 | `EnergyTransMoveTest`・`EnergyTransRejectionTest` |
| このカードがねむり・マヒ・こんらんなら使えない（どくだけなら使える。移動元・移動先の特殊状態は関係しない） | p.16、p.322、p.323 | `SpecialConditionTest`（8 通り） |
| 手札からエネルギーをつけた回数を使わない。乱数を使わない | p.16 の解説、p.310 | `test_attaching_from_hand_is_a_separate_action`、`test_moves_the_same_card` |
| ワザ・にげるに必要なエネルギーは、そのときついているエネルギーで決まる（つけかえで変わる） | p.311、p.320 | `CostRecomputationTest` |
| 進化・にげる・ポケモンいれかえ・ふきとばし・きぜつとの関係 | p.310、p.311、p.313、p.323 | `EvolutionInterplayTest` |
| ログ `pokemon_power`（宣言）・`move_energy`（つけかえ）。ログの監査の組み立て直しに加え、壊したログ・状態を見つける | p.311 | test_bulbasaur_games_v0_5.py `LogAuditMoveEnergyTest` |
| フシギダネ（やどりぎのタネ: 与えたら 1 個とりのぞく）・フシギソウ（つるのむち・どくのこな: コインなしでどく状態）・フシギバナ（ソーラービーム）。照合した印刷の文面・最新の説明・出典 | p.13・p.14・p.16 | test_bulbasaur_line_v0_5.py、test_effects.py |
| 60 枚のデッキで、正式な開始から勝敗まで（48 局。エナジートランス 383 回・特殊状態で拒否 8 回・つけかえたエネルギーのトラッシュ 13 回など）。ログ・書き出しの監査 | — | test_bulbasaur_games_v0_5.py |
| 前の版（v0.4e の c1e13ec）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.5-verification.md](v0.5-verification.md)（`python3 tools/compare_engine_versions.py --base c1e13ec`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（フシギバナの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py`（小さな実行はテストに含む）。結果は [v0.5-verification.md](v0.5-verification.md) |
| エナジートランスの移動元・移動先の特殊状態 | ベンチのフシギバナから、特殊状態のバトル場のポケモンを移動元・移動先にする盤面は、盤面を直接作ったテストで確かめた |

### 未実装

- 1 回の使用で 2 枚以上をつけかえる（実装上の仮定で 1 回 1 枚。結果は同じ。[energy-transfer-v0.5.md](energy-transfer-v0.5.md) 3 章）
- 特殊エネルギー（レインボーエネルギーなど。p.16 の解説は「草エネルギーとしてあつかわれる」とする）
- ほかのポケモンパワー（上の「未実装」と [architecture-v0.5.md](architecture-v0.5.md) 9 章）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` は加えていない（v0.5 の対応カードの処理で、原典で決められない場合は見つからなかった）。11 件は v0.4e と同じ。
- 実装上の仮定: 1 回の使用で 1 枚、条件にしたがえない使用は宣言もなかったものとして拒否する（[pokemon-powers-v0.5.md](pokemon-powers-v0.5.md) 3 章）。
- SUPPORTED: どく状態のフシギバナが使えること、つけかえが手札からつけることではないこと、移すのがエネルギーカード（同じカード）であること（[venusaur-v0.5.md](venusaur-v0.5.md) 3 章）。

## v0.6 で加えたもの（あまごいとカメックス）

カメックスのポケモンパワー「あまごい」とワザ「ハイドロポンプ」、進化元のゼニガメ・カメールを加えました（[アーキテクチャ](architecture-v0.6.md)）。原典の照合と裁定（R1〜R15・H1〜H5）は [rain-dance-v0.6.md](rain-dance-v0.6.md)、確かめた結果は [v0.6-verification.md](v0.6-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| あまごい: 自分の番の中で何度でも、自分の手札の「水」の基本エネルギーカード 1 枚（同じ uid）を、自分の場の「水」ポケモン（バトル場・ベンチ・カメックス自身）につける。番は終わらない。乱数を使わない | p.90、p.311、p.323（R1〜R8・R14） | test_rain_dance_v0_6.py `RainDanceAttachTest` |
| このカードがねむり・マヒ・こんらんなら使えない（どくなら使える。つける先の特殊状態は関係しない） | p.90、p.322、p.323（R9・R10） | `SpecialConditionTest` |
| 手札にないカード・相手のカード・水でないエネルギー・水でないポケモン・相手のポケモン・移動元の指定・決定を待つ間・相手の番・ワザのあとを拒否し、状態・乱数・ログを変えない | p.90、p.309〜p.311 | `RejectionTest` |
| 通常の操作（p.310）の回数を変えない。通常の操作でつけたあとも使える（R12。SUPPORTED）。あまごいでつけた枚数を別に数える（`energy_attached_by_powers_this_turn`。番の最初に 0。不変条件でログと対応） | p.90、p.307、p.310 | `NormalAttachmentTest`・`LogSerializationInvariantTest` |
| 手札から場へ動かす共通の処理（`zones.attach_energy_from_hand`。通常の操作と共通） | p.310 | `test_engine_never_moves_cards_on_an_unchecked_path`・すべての通常の操作のテスト |
| 進化した番のカメックスが使える（R15）。進化前のカメールは使えない。つけたエネルギーは進化・入れ替え・にげるでついたまま、きぜつでトラッシュ。ワザ・にげるに必要なエネルギーはそのときついているもので決まる | p.310、p.311、p.313、p.320、p.323 | `InteractionTest` |
| ハイドロポンプ: 必要な 3 個より多い「水」エネルギー 1 個につき 10 を 2 個まで、基本となるダメージに加える | p.90、p.88 の解説、p.320、p.321（H1〜H5） | test_squirtle_line_v0_6.py `HydroPumpTest` |
| ゼニガメ（あわ・からにこもる）・カメール（からにこもる・かみつく）と、ゼニガメ → カメール → カメックスの進化 | p.87、p.88、p.310 | test_squirtle_line_v0_6.py |
| ログ `power_attach_energy`。ログの監査で手札とあまごいを組み立て直し、壊したログ・状態を見つける（12 通り） | p.311 | test_blastoise_games_v0_6.py `LogAuditRainDanceTest` |
| 書き出しの形式 9（形式 1〜8 は、あまごいでつけた枚数が 0 でなければ `ValueError`） | — | `test_format_9`・書き出しの監査 |
| 60 枚のデッキで、正式な開始から勝敗まで（80 局。あまごい 187 回・ベンチのカメックスから 46 回・通常の操作のあとの使用 105 回・R13 で止めた 17 回・つけたエネルギーのトラッシュ 21 回など）。ログ・書き出しの監査 | — | test_blastoise_games_v0_6.py |
| 前の版（v0.5 の 0fbc3ab）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.6-verification.md](v0.6-verification.md)（`python3 tools/compare_engine_versions.py --base 0fbc3ab`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（カメックスの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py`（小さな実行はテストに含む）。結果は [v0.6-verification.md](v0.6-verification.md) |

### 未実装

- 1 回の使用で 2 枚以上をつける（実装上の仮定で 1 回 1 枚。結果は同じ。R3）
- 特殊エネルギー（レインボーエネルギーは手札では色を持たないので、あまごいでつけられない。p.298）
- ほかのポケモンパワー（上の「未実装」と [architecture-v0.6.md](architecture-v0.6.md) 12 章）

### 原典未確認・未解決

- 新しい `UNRESOLVED_ATTACH_AFTER_POWER_ATTACH`（R13。上の「裁定が未解決」）。v0.5 までの 11 件は変えていない（12 件）。
- 実装上の仮定: 1 回の使用で 1 枚（R3）、必要なエネルギーがすべて同じタイプのワザだけを `ExtraEnergyDamage` に登録できる（H5）。
- SUPPORTED: バトル場・ベンチのどちらにもつけられる（R6）、どくのカメックスが使える・つける先の特殊状態は関係しない（R9・R10）、通常の操作のあとのあまごい（R12）、進化した番に使える（R15）、ハイドロポンプの数え方（H3）。

## v0.7 で加えたもの（ダメージスワップとフーディン）

フーディンのポケモンパワー「ダメージスワップ」とワザ「あやしいひかり」、進化元のケーシィ（ねんりき）・ユンゲラー（じこさいせい・ちょうねんりき）を加えました（[アーキテクチャ](architecture-v0.7.md)）。原典の照合と裁定は [damage-swap-v0.7.md](damage-swap-v0.7.md)（S1〜S25・A4）と [alakazam-line-v0.7.md](alakazam-line-v0.7.md)（K1〜K10）、確かめた結果は [v0.7-verification.md](v0.7-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| ダメージスワップ: 自分の番の中（ワザの前）で何度でも、自分の場のポケモン（バトル場・ベンチ・フーディン自身）にのっているダメージカウンター 1 個を、自分の場の別のポケモンへのせかえる。バトル場・ベンチのどちらのフーディンでも使える。番は終わらない。乱数を使わない | p.153、p.308、p.311、p.323（S1〜S6・S10〜S15・S21） | test_damage_swap_v0_7.py `MoveTest` |
| のせるとダメージが HP と同じか大きくなる（きぜつする）ポケモンには移せない（状態を変える前に `WOULD_KNOCK_OUT`）。きぜつの処理は起こらない | p.153、p.319、p.320、p.323（S16〜S18・S24・A4） | `KnockOutProhibitionTest` |
| このカードがねむり・マヒ・こんらんなら使えない（選ばせるものより先に確かめる）。どくなら使える。移動元・移動先の特殊状態は関係しない | p.153、p.322、p.323（S7〜S9） | `RejectionTest`・`MoveTest` |
| 選ばせるものの不足・エネルギーの指定・相手のポケモン・ない番号・同じポケモン・カウンターのない移動元・相手の番・決定を待つ間を拒否し、状態・乱数・ログを変えない | p.153、p.309〜p.311 | `RejectionTest` |
| 移したカウンターはダメージではない（弱点・抵抗力・プラスパワー・ディフェンダー・「ダメージを受けない」状態を計算しない）。きずぐすり・じこさいせいでとりのぞける。進化・にげるでついていく。あまごいの枚数（R13）に数えない | p.310、p.311、p.320、p.323（S19・S20・S22・S23・S25） | `InteractionTest`・`test_moved_counters_are_not_damage` |
| ケーシィ（ねんりき）・ユンゲラー（じこさいせい・ちょうねんりき）・フーディン（あやしいひかり）と、ケーシィ → ユンゲラー → フーディンの進化。こんらんの超のポケモンは自分の弱点で 40 | p.149、p.151、p.153、p.310、p.322（K1〜K10） | test_alakazam_line_v0_7.py |
| じこさいせい: ワザを使うプレイヤーが、ついている「超」の基本エネルギーカードから 1 枚選んでトラッシュし（決定 `DISCARD_ENERGY`）、ダメージカウンターをすべてとりのぞく | p.151、p.309、p.320（K2〜K6） | `KadabraRecoverTest` |
| ログ `move_damage_counter`・`discard_energy`・`remove_all_damage_counters`。ログの監査でダメージカウンターの移動・じこさいせいを組み立て直し、壊したログ・状態を見つける（17 通り・きぜつするダメージ・じこさいせい 5 通り） | p.311 | test_alakazam_games_v0_7.py `LogAuditDamageSwapTest`・`LogAuditRecoverTest` |
| 書き出しは形式 9 のまま（新しい形式・状態の項目を加えていない） | — | `test_no_new_format`・書き出しの監査 |
| 60 枚のデッキで、正式な開始から勝敗まで（80 局。ダメージスワップ 1,000 回・ベンチのフーディンから 422 回・きぜつさせる移動の拒否 20 回・じこさいせい 37 回など）。ログ・書き出しの監査 | — | test_alakazam_games_v0_7.py |
| 前の版（v0.6 の 787fff9）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.7-verification.md](v0.7-verification.md)（`python3 tools/compare_engine_versions.py --base 787fff9`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（フーディンの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario alakazam --scenario alakazam_mixed`（小さな実行はテストに含む）。結果は [v0.7-verification.md](v0.7-verification.md) |
| じこさいせいで「超」エネルギーカードをトラッシュできないとき（K3。効果はなくなる） | ワザに必要なエネルギー（超超）は今の対応カードでは「超」の基本エネルギーでしか払えないので起こらない。起こったらエンジンの不具合として `RuntimeError`（`test_unreachable_case_stops_loudly`）。特殊エネルギーを加えるときに処理とテストを加える |

### 未実装

- 1 回の使用で 2 個以上を移す（実装上の仮定で 1 回 1 個。たどりつける状態は同じ。S3・S18）
- 退化・進化前のワザを使う効果（ダメージカウンターの扱いを原典で確かめる。[architecture-v0.7.md](architecture-v0.7.md) 13 章）
- ほかのポケモンパワー（常にはたらく・パワーを止める・回数の制限・割り込み型。上の「未実装」と [architecture-v0.7.md](architecture-v0.7.md) 13 章）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードはない（ダメージスワップ・ケーシィの系統で原典で決められない場合は見つからなかった）。v0.6 までの 12 件は変えていない（R13 を含む）。
- 実装上の仮定: 1 回の使用で 1 個（S3）、途中の状態はない（S18）、不正な宣言は宣言もなかったものとして拒否（A4。v0.5 の P12）、じこさいせいはエネルギーが 1 枚でも決定を出す（K2）。
- SUPPORTED: フーディン自身が移動元（S5）、進化した番に使える（S6）、どくのフーディンが使える（S8）、移動元・移動先の特殊状態は関係しない（S9）、ベンチ → バトル場・ベンチ → ベンチ（S12）、ほかのパワーとの関係（S20）、じこさいせいでトラッシュするカードを選ぶのはワザを使うプレイヤー（K2）、カウンターがなくてもじこさいせいを使える（K4）。

## v0.8 で加えたもの（かがくへんかガスとベトベトン）

ベトベトン（PMCG3-007）のポケモンパワー「かがくへんかガス」とワザ「ヘドロこうげき」、進化元のロケット団のベトベター（PMCG4-004。どくガス・ねばりつく）を加えました（[アーキテクチャ](architecture-v0.8.md)）。原典の照合と裁定は [chemical-gas-v0.8.md](chemical-gas-v0.8.md)（G1〜G33・A4）と [grimer-line-v0.8.md](grimer-line-v0.8.md)（M1〜M9）、常にはたらく効果の求め方は [continuous-effects-v0.8.md](continuous-effects-v0.8.md)、確かめた結果は [v0.8-verification.md](v0.8-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| かがくへんかガスは常にはたらいていて、使用を宣言しない（`UsePokemonPower` は `POWER_NOT_DECLARABLE`）。はたらいているかは、今の状態（場・いちばん上のカード・特殊状態）から求める（状態・書き出しの形式・ログのイベントを加えていない） | p.48、p.311、p.323（G1・G30） | test_chemical_gas_v0_8.py `test_the_gas_is_not_declared`・`GasEvaluationTest` |
| 場（バトル場・ベンチ）にいるかぎり、両方のプレイヤーの「かがくへんかガス」以外のすべての特殊能力（エナジートランス・あまごい・ダメージスワップ）を使えなくする（`POWER_SUPPRESSED`。宣言の前に拒否し、状態・乱数・ログを変えない）。手札・山札・トラッシュ・サイドでははたらかない | p.48、p.308、p.323（G2〜G5・G22〜G24・G31） | `SuppressionTest`（16 通りの盤面 × 3 つの特殊能力） |
| ベトベトンがねむり・マヒ・こんらんならはたらかない（どくならはたらく）。複数のベトベトンは 1 匹でもはたらいていれば消す。かがくへんかガスどうしは消し合わない | p.48、p.322、p.323（G9〜G12・G14・G20・G21） | `GasEvaluationTest`・`SuppressionTest` |
| 進化した番からはたらく。きぜつ・特殊状態からの回復（ねむりのコイン・マヒの回復・にげる・ポケモンいれかえ・ふきとばし・進化）のあと、同じ番でも答えが変わる。すませた特殊能力の結果は戻さない | p.310、p.311、p.322、p.323（G13・G15・G17・G19・G25〜G27） | `TransitionTest` |
| ワザ・トレーナー・手札からつける通常の操作・進化・にげる・番の終わりは止めない。R13（`UNRESOLVED_ATTACH_AFTER_POWER_ATTACH`）は変えていない | p.48、p.309、p.310（G8・G28・G29） | `OtherActionsTest`・`test_r13_is_unchanged` |
| ロケット団のベトベター（どくガス: ダメージなし・コインなしでどく。ねばりつく: コインで「おもて」なら 10 + 20 でマヒ）・ベトベトン（ヘドロこうげき: 30・コインでどく）と、ベトベター → ベトベトンの進化 | p.45、p.48、p.309、p.310、p.320、p.321（M1〜M9） | test_grimer_line_v0_8.py |
| ログの監査で、特殊能力の宣言のたびに、その時点の場（組み立て直したいちばん上のカード・ねむり・マヒ・こんらん）ではたらいているかがくへんかガスを求めて、消されている特殊能力の使用・かがくへんかガスの宣言がないことを確かめる | p.311 | test_muk_games_v0_8.py `LogAuditGasTest` |
| 保存（pickle・`copy.deepcopy`・`clone`・形式 9）と復元のあとも、同じ答え・同じ結果 | — | `SaveRestoreTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（80 局。かがくへんかガスで拒否 310 回（エナジートランス 125・あまごい 32・ダメージスワップ 153）・自分のベトベトンで 206・相手のベトベトンで 145・はたらいたあとにまた使った 83 回・ベトベトンが場にいて力が消えているときに使った 24 回など）。ログ・書き出しの監査 | — | test_muk_games_v0_8.py |
| 前の版（v0.7 の 22cbe24）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.8-verification.md](v0.8-verification.md)（`python3 tools/compare_engine_versions.py --base 22cbe24`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（ベトベトンの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario muk --scenario muk_mixed`（小さな実行はテストに含む）。結果は [v0.8-verification.md](v0.8-verification.md) |
| 「その力も消える」（常にはたらく・自動的にはたらく特殊能力の効果を消す） | 規定は確かめた（G6・G7）が、v0.8 の対応カードに、かがくへんかガスのほかの常にはたらく・自動的にはたらく特殊能力がないので、処理する対象がない |

### 未実装

- ベトベトンの退化・手札に戻す効果（規定は G16・G18。いちばん上のカードで決めているので、加えればそのまま反映される）
- 期限のある「特殊能力を消す」効果（まきちらせ！ベトベトガス p.265・ドガースのふしぎなガス p.52）、自動的にはたらく特殊能力（[architecture-v0.8.md](architecture-v0.8.md) 14 章）
- 化石の秘密のベトベター（PMCG3-003。「ちいさくなる」の持続する効果が未実装。参照カード。v0.37 で、v0.31 の `DamageReduction` を使って対応にした）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードはない（かがくへんかガス・ベトベターの系統で原典で決められない場合は見つからなかった）。v0.7 までの 12 件は変えていない（R13 を含む）。
- 実装上の仮定: かがくへんかガスの宣言を拒否するコード（G30）、拒否のコードの順番（G32）、消された特殊能力の使用は宣言もなかったものとして拒否（v0.5 の P12 と同じ）。
- SUPPORTED: 「使えず」と「その力も消える」の書き分け（G6）、どくのベトベトンははたらく（G12）、特殊状態から回復したらまたはたらく（G13）、すませた特殊能力の結果は戻さない（G27）、ねばりつくの相手がきぜつしたらマヒにしない（M5）、「ダメージを受けない」相手にもねばりつくのコインを投げてマヒにする（M6）。

## v0.9 で加えたもの（とうめいとゴースト）

化石の秘密のゴースト（PMCG3-030）のポケモンパワー「とうめい」とワザ「あくむ」、進化元の化石の秘密のゴース（PMCG3-029。したでなめる・エナジーへんかん）を加えました（[アーキテクチャ](architecture-v0.9.md)）。原典の照合と裁定は [transparency-v0.9.md](transparency-v0.9.md)（T1〜T42・A4）と [haunter-line-v0.9.md](haunter-line-v0.9.md)（H1〜H13）、自動的にはたらく特殊能力の仕組みは [automatic-powers-v0.9.md](automatic-powers-v0.9.md)、確かめた結果は [v0.9-verification.md](v0.9-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 「とうめい」は自動的にはたらき、使用を宣言しない（`UsePokemonPower` は `POWER_NOT_DECLARABLE`。かがくへんかガスがはたらいていても同じコード） | p.159、p.323（T1・T37） | test_transparency_v0_9.py `test_cannot_be_declared`・`test_declaring_under_the_gas_is_not_declarable` |
| ワザによってダメージ（最終ダメージが 0 より大きい）や効果（どく・ねむり・マヒ・こんらん・入れ替え）を受けるとき、ゴースト側のプレイヤーがコインを投げ、「おもて」ならそのワザのダメージと効果をすべて受けない。1 つのワザにつき 1 匹 1 回で、結果をそのワザの残りの要素に使う | p.159、p.160、p.309、p.320（T2〜T6・T22・T23・T28・T32・T33） | `BasicTest`・`OneCoinPerAttackTest` |
| ワザのコインとの順番は要素の順番どおり（みだれづき・ねばりつくはワザのコインが先、でんげきの自分へのダメージのコインはあと）。最終ダメージ（弱点・抵抗力・プラスパワー・ディフェンダー）が決まってから評価し、0 なら投げない | p.309、p.321（T19・T20・T21・T39・T40） | `OneCoinPerAttackTest`・`DamageCalculationTest` |
| ねむり・マヒ・こんらんなら消える（コインを投げない）。どくでははたらく。回復したら、またはたらく。進化した直後からはたらく | p.160、p.310、p.323（T9〜T13・T16・T38） | `BasicTest` |
| かがくへんかガスがはたらいていれば消える（自分・相手のどちらのベトベトンでも。v0.8 の判定を使う）。ベトベトンがきぜつ・こんらんしたら、またはたらく | p.48、p.323（T14・T15。A4-3） | `ChemicalGasTest` |
| ワザは失敗にならない（エネルギーはついたまま・番は終わる）。ワザを使う側への要素は処理する。受けなかったら「ダメージを与えたら」の回復は起こらない。受けなかったダメージではきぜつしない | p.159、p.309、p.319、p.321（T17・T18・T31・T41。A4-2） | `AttackSucceedsTest`・`test_thundershock_power_coin_before_the_attackers_self_damage` |
| トレーナー・特殊能力・ポケモンチェックのどく・こんらんの 20 にははたらかない。「ふきとばし」で相手がベンチのゴーストを選んでバトル場に出すときは評価しない | p.159、p.321、p.323（T11・T23・T29・T30・T34・T35） | `NotAnAttackTest`・`test_whirlwind_choosing_a_bench_haunter_needs_no_coin` |
| ベンチ・自分のワザ・複数のポケモン・同じワザの中の記録（関数を直接呼ぶ。テスト専用の自分へのダメージの効果） | p.159（T7・T8・T24〜T26） | `DirectReceptionTest` |
| 化石の秘密のゴース（したでなめる: コインでマヒ。エナジーへんかん: トラッシュのエネルギーカードを最大 2 枚、ワザの途中の決定で選んで手札に加え、その後、自分に 10）・ゴースト（あくむ: 10 のあとコインなしでねむり）と、ゴース → ゴーストの進化 | p.158、p.160、p.309、p.310、p.320〜p.322（H1〜H13） | test_haunter_line_v0_9.py |
| 受け付けるか・拒否のコードがコインの結果で変わらない（相手がゴーストのとき。27 のワザ × こんらん × 6 つの状態 × かがくへんかガス、16 通りのコイン） | p.309 | `CoinIndependenceTest` |
| 処理の途中の内部の誤り（注入）・拒否で、渡した状態・乱数・ログは変わらない。保存（pickle・deepcopy・形式 9）と復元のあとも同じ結果（決定のあとでコインを投げ直さない） | — | `AtomicityTest`・`SaveRestoreTest` |
| ログの監査で、判定（`evade_check`）の前のコイン・判定のあとの処理・受けないと決まったポケモンが受けていないこと・はたらいている「とうめい」の判定のないダメージと効果・エナジーへんかんのトラッシュから手札、を確かめる。ログを 17 種類書きかえて、それぞれを見つける | p.159、p.160 | test_haunter_games_v0_9.py `LogAuditTransparencyTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（80 局。ゴーストへの進化 161 回・判定 207 回（「おもて」97・「うら」110）・受けなかったダメージ 56 件（合計 940）・受けなかった効果 53 件・かがくへんかガスで消えていたゴーストへのワザ 91 回・特殊状態で消えていたゴーストへのワザ 15 回・T19b で止めた 43 回など）。ログ・書き出しの監査 | — | test_haunter_games_v0_9.py |
| 前の版（v0.8 の d057f57）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.9-verification.md](v0.9-verification.md)（`python3 tools/compare_engine_versions.py --base d057f57`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（ゴーストの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario haunter --scenario haunter_muk`（小さな実行はテストに含む）。結果は [v0.9-verification.md](v0.9-verification.md) |
| ベンチのゴースト・自分のワザで自分を対象にするワザ・複数のポケモンへのワザでの「とうめい」 | 規定は確かめた（T7・T8・T24〜T26）が、対応カードにそのワザがないので、自然な対戦では起こらない（ベンチでの判定 0 回）。関数を直接呼ぶテストとテスト専用の効果で確かめた |
| 自分への効果のワザ（かたまる・からにこもる・じこさいせい・回復）と「とうめい」 | 対応カードで「とうめい」を持つポケモンがそのワザを使わないので、評価していない（未到達。[automatic-powers-v0.9.md](automatic-powers-v0.9.md) 2.1） |

### 未実装

- 「とうめい」のほかの自動的にはたらく特殊能力（カイリキー［はんげき］など）、ベンチ・複数のポケモンにダメージや効果を与えるワザ、ワザでほかのポケモンにエネルギーをつける効果（T36）（[architecture-v0.9.md](architecture-v0.9.md) 14 章）
- 第1弾のゴースト（PMCG1-047。「ゆめくい」のワザの失敗が未実装。参照カード。v0.45 で対応にした）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードは 2 件（`UNRESOLVED_EVADED_EFFECT_COIN`・`UNRESOLVED_RECOVER_ZERO_ENERGY`）。v0.8 までの 12 件は変えていない（R13 を含む）。T27（複数の「とうめい」のポケモンのコインの順番）は起こらないので止める処理を加えていない。
- 実装上の仮定: 宣言を拒否するコード（T37）、ログの形（`evade_check`・`attack_evaded`・`recover_energy`）、ワザ 1 回の中だけの記録（`AttackUse.reception`）、エナジーへんかんを決定で選ぶこと（H10）。
- SUPPORTED: 1 つのワザにつき 1 回（T4）、「うら」のあとで投げ直さない（T6）、どくでははたらく（T12）、回復したらまたはたらく（T13）、ワザのコインとの順番（T19）、最終ダメージが決まってから評価（T20）、最終ダメージ 0 なら投げない（T21）、記録の結果をワザの残りに使う（T32）、ディフェンダーとの関係（T39）、ダメージの量のコインが先（T40）、「ダメージを与えたら」の回復は起こらない（T41）、トラッシュにエネルギーがなければ自分へのダメージだけ（H5）、自分へのダメージの計算（H7）。

## v0.10 で加えたもの（はんげきとカイリキー）

カイリキー（PMCG1-057）のポケモンパワー「はんげき」とワザ「ちきゅうなげ」、進化元のゴーリキー（PMCG1-055。からてチョップ・じごくぐるま）を加えました（ワンリキーは v0.1 から。[アーキテクチャ](architecture-v0.10.md)）。原典の照合と裁定は [counterattack-v0.10.md](counterattack-v0.10.md)（C1〜C43・A4）と [machamp-line-v0.10.md](machamp-line-v0.10.md)（M1〜M12）、ダメージを受けたあとに自動的にはたらく特殊能力の仕組みは [post-damage-powers-v0.10.md](post-damage-powers-v0.10.md)、確かめた結果は [v0.10-verification.md](v0.10-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 「はんげき」は自動的にはたらき、使用を宣言しない（`UsePokemonPower` は `POWER_NOT_DECLARABLE`） | p.192、p.323（C1） | test_counterattack_v0_10.py `test_cannot_be_declared` |
| 相手のワザのダメージ（最終ダメージが 0 より大きい）を受けたとき、ダメージを与えたポケモン（ワザを使ったポケモン）に、弱点・抵抗力に関係なく 10。受けたダメージの量・カイリキーのきぜつによらない。ワザごとに何度でも | p.192、p.203（C2・C3・C10〜C12・C17・C41・C42） | `BasicTest` |
| 自分のワザ・こんらんの 20・どく・ダメージスワップ・特殊能力のダメージ・0 ダメージ・ダメージのないワザでははたらかない。「はんげき」の 10 は特殊能力によるダメージで、ディフェンダーで減らず、別の「はんげき」をはたらかせない（連鎖しない） | p.138、p.245、p.319〜p.322（C4〜C8・C13・C14・C37・C40） | `SourceTest`・`test_defender_on_the_attacker_does_not_reduce` |
| ダメージを受けるとき、すでにねむり・マヒ・こんらんならはたらかない。どくでははたらく。同じワザの効果でダメージのあとに特殊状態になってもはたらく。回復したら、またはたらく | p.192、p.20（C19〜C23・C26） | `ConditionTest` |
| かがくへんかガスがはたらいていれば消える（自分・相手のどちらのベトベトンでも。v0.8 の判定を使う）。ベトベトンが場をはなれたら、またはたらく | p.48、p.323（C24・C25） | `GasTest` |
| 与えるのは、ワザのダメージの処理（自分へのダメージを含む）のあと、ダメージ以外の効果（ワザのコイン・特殊状態・入れ替え・回復）の前。「はんげき」できぜつしたワザを使ったポケモンの回復は処理せず、相手への入れ替えは処理する。自分へのダメージですでにきぜつしていれば与えない | p.89、p.309、p.320、p.321（C15・C16・C27〜C29） | `OrderTest` |
| きぜつ・サイド・交代・勝ち負けはワザのあと（v0.2f のまま）。カイリキーだけ・ワザを使ったポケモンだけ・1 つのワザによる同時のきぜつ（サドン・デスを含む）。「はんげき」のきぜつのサイドはカイリキーの持ち主が取る | p.311、p.323、p.324（C17・C30〜C33・C38。A4-1・A4-6） | `KnockOutTest` |
| ゴーリキー（からてチョップ: 50 − 自分のダメージカウンターの数 × 10 が基本となるダメージ、0 以下ならダメージを与えない。じごくぐるま: 60 のあと自分にも 20）・カイリキー（ちきゅうなげ 60）と、ワンリキー → ゴーリキー → カイリキーの進化 | p.189、p.190、p.192、p.310、p.319〜p.321（M1〜M12） | test_machamp_line_v0_10.py |
| 受け付けるか・拒否のコードがコインの結果で変わらない（相手の対戦ポケモンがカイリキーのとき。登録表のワザ × こんらん × カイリキーの 5 つの状態 × あと 10 で HP か、8 通りのコイン） | p.309 | `CoinIndependenceTest` |
| 処理の途中の内部の誤り（注入）・拒否で、渡した状態・乱数・ログは変わらない。保存（pickle・deepcopy・形式 9）と復元のあとも同じ結果（決定のあとで「はんげき」を二度与えない） | — | `AtomicityTest`・`SaveRestoreTest` |
| ワザの途中の決定（ふきとばし）を待つ間だけ、「はんげき」で HP 以上になったワザを使ったポケモンが場に残る（不変条件の例外は、決定の `context` とログで確かめる狭いもの） | p.309、p.89（C16・C30） | `InvariantTest` |
| ログの監査で、はたらいた「はんげき」がそのワザの中に 1 回あり、ダメージ以外の効果・きぜつより先にあること、はたらかないはずの「はんげき」がないこと、相手・量・ダメージ・きぜつの印・回復・ほかのきぜつを確かめる。ログを 18 種類書きかえて、それぞれを見つける | p.89、p.192 | test_machamp_games_v0_10.py `LogAuditCounterattackTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（80 局。カイリキーへの進化 50 回・「はんげき」67 回（合計 670）・ワザを使ったポケモンをきぜつさせた 11 回・きぜつしたカイリキーの「はんげき」2 回・かがくへんかガスで消えていたカイリキーへのワザ 3 回・特殊状態で消えていたカイリキーへのワザ 1 回・C18 で止めた 1 回など）。ログ・書き出しの監査 | — | test_machamp_games_v0_10.py |
| 前の版（v0.9 の 995504e）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.10-verification.md](v0.10-verification.md)（`python3 tools/compare_engine_versions.py --base 995504e`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（カイリキーの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario machamp --scenario machamp_mixed`（小さな実行はテストに含む）。結果は [v0.10-verification.md](v0.10-verification.md) |
| ベンチのカイリキーの「はんげき」・「とうめい」で受けなかったダメージ・「ダメージを受けない」状態のカイリキー | 規定は確かめた（C9・C36）が、対応カードにベンチにダメージを与えるワザがなく、カイリキーは「とうめい」「かたまる」を持たないので、自然な対戦では起こらない（ベンチからの「はんげき」0 回）。関数を直接呼ぶテストで確かめた |
| 1 つのワザで 2 つ以上の「はんげき」 | 対応カードで起こらない（C34・C35）。起こったらエンジンの不具合として止めることを確かめた（`test_two_pending_counters_are_not_ordered`） |

### 未実装

- 「はんげき」のほかの「ダメージを受けたとき」にはたらく特殊能力（［ショックボム］・［わるいねぞう］・［どくのたいえき］）とワザ（「こうらがえし」・「クロスカウンター」）、きぜつを取り消す特殊能力（サカキのカイリキーの［こんじょう］。v0.11 で対応した）、ベンチ・複数のポケモンにダメージを与えるワザ（[architecture-v0.10.md](architecture-v0.10.md) 17 章）
- サカキのカイリキー（PMCG6-061。v0.10 では参照カード。v0.11 で対応した）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードは 1 件（`UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT`。C18 (b)）。v0.9 までの 14 件は変えていない（R13・T19b・H4 を含む）。コードのない T27 も変えていない。C34・C35（複数の「はんげき」の順番）は起こらないので止める処理（コード）を加えていない。
- 実装上の仮定: 宣言を拒否するコード（C1）、ログの形（`counterattack`・`counterattack_skipped`・`drain_heal_skipped`）、ワザ 1 回の中だけの記録（`AttackUse.counterattacks`）、自分へのダメージですでにきぜつしている相手に与えない（C15。与えても結果は同じ）。
- SUPPORTED: 与える時点（C2・C27〜C29）、特殊能力によるダメージ（C13）、連鎖しない（C14）、与える相手がいないとき（C15）、「はんげき」できぜつしたあとの効果（C16）、どくでははたらく（C22）、回復したらまたはたらく（C26）、ディフェンダー・プラスパワー（C37）、からてチョップの 1 段階（M4）・ダメージカウンターを数える（M7）、じごくぐるまの自分へのダメージの計算（M9）。
- 『ポケモンカード ファンクラブ vol.3』の改訂文面（二次資料の情報）は、誌面を確かめられなかったので使っていない。


## v0.11 で加えたもの（こんじょうとサカキのカイリキー）

サカキのカイリキー（PMCG6-061）のポケモンパワー「こんじょう」とワザ「ハリケーンパンチ」、進化元のサカキのワンリキー（PMCG6-057。チョップ・いかりのスーパーパンチ）・サカキのゴーリキー（PMCG6-059。いちかばちか・じごくがため）を加えました（[アーキテクチャ](architecture-v0.11.md)）。原典の照合と裁定は [guts-v0.11.md](guts-v0.11.md)（G1〜G42・A4〜A6）と [giovanni-machamp-line-v0.11.md](giovanni-machamp-line-v0.11.md)（L1〜L14）、きぜつの判定ときぜつの処理のあいだの仕組みは [ko-prevention-v0.11.md](ko-prevention-v0.11.md)、確かめた結果は [v0.11-verification.md](v0.11-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 「こんじょう」は使用を宣言する特殊能力で、使うかは持ち主が決める（強制ではない）。決められたとき（相手のワザによるダメージで「きぜつ」するとき）にしか使えず、`UsePokemonPower` は `POWER_NOT_USABLE_NOW` | p.193、p.311、p.100（G1・G10・G41。A4） | test_guts_v0_11.py `RegistrationTest`・`UseTest` |
| 使うかの決定（`ko_prevention`。選ぶ数 0〜1。ワザを使われた側のプレイヤー）を、ワザの要素をすべて処理したあと、きぜつの処理（トラッシュ・サイド・交代・勝ち負け）の前に出す。決定の時点ではコインを投げていない。待つ間はほかの操作をできない。答えのあとは、同じきぜつの判定で 2 度決めない | p.309、p.311、p.323、p.324（G2・G12〜G14・G32・G42） | `OfferTest`・`DecisionTest` |
| 使うと答えたら宣言してコインを 1 枚（持ち主）。「おもて」なら「きぜつ」せず残り HP 10（ダメージ = HP − 10。ダメージは受けたまま）、「うら」・使わないならふつうにきぜつ | p.193、p.285、p.311、p.319（G11・G13・G15・G17〜G24） | `UseTest` |
| 相手のワザによるダメージ（最終ダメージが 0 より大きい）だけ。自分のワザ・こんらんの 20・どく・「はんげき」の 10・ダメージスワップでは使えない | p.193、p.320、p.321（G3〜G7） | `SourceTest` |
| ダメージを受けるとき、すでにねむり・マヒ・こんらんなら使えない。どくは関係しない。かがくへんかガスがはたらいていれば使えない（v0.8 の判定を使う）。場所（ベンチ）は見ない | p.193、p.48、p.323（G8・G25〜G31） | `ConditionAndGasTest` |
| 生き残ったらサイドは取られず、交代もない。最後のポケモン・最後のサイド。ワザを使ったポケモンも HP 以上なら、こんじょうのあとで同時にきぜつ。C18 は変えない | p.311、p.323、p.324（G33〜G39） | `KnockOutAndPrizeTest` |
| こんじょうを使えるポケモンにワザのダメージで HP 以上のダメージを与えうるうえ、同じワザで効果を与えるワザは、宣言の前に止める（G37）。ワザの実装が宣言する効果の種類と、実装の呼び出しが合う | p.89、p.309（G37） | `G37Test`・`KoPreventionAttackEffectTest` |
| サカキのワンリキー（チョップ・いかりのスーパーパンチ）・サカキのゴーリキー（いちかばちか・じごくがため）・サカキのカイリキー（ハリケーンパンチ）と、進化の系統 | p.189、p.191、p.193、p.310、p.320、p.321（L1〜L14） | test_giovanni_machamp_line_v0_11.py |
| 受け付けるか・拒否のコードがコインの結果で変わらない（v0.11 の 5 つのワザを加えた） | p.309 | `CoinIndependenceTest`（test_effect_preflight_v0_3d.py・test_counterattack_v0_10.py） |
| 決定を待つ状態の保存（pickle・deepcopy・clone）と再開で同じ結果。拒否・不正な答えで状態・乱数・ログは変わらない | — | `DecisionTest`・test_giovanni_games_v0_11.py `test_replay_and_save_restore_at_the_decision` |
| 決定を待つ間だけ、HP 以上のダメージのポケモン（決定の対象と、同じワザで HP 以上になったワザを使ったポケモン）が場に残る（不変条件の狭い例外）。決定の形・ログとの対応を不変条件で確かめる | p.309 | `_ko_prevention_awaiting`・`_ko_prevention_decision_problems`（test_guts_v0_11.py の各テストの `check_invariants`） |
| ログの監査で、こんじょうの決定の答え・宣言・コイン・結果・残り HP・きぜつ・サイドの対応を確かめる。ログを 14 種類書きかえて、それぞれを見つける | p.193、p.311 | test_giovanni_games_v0_11.py `LogAuditGutsTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（100 局。サカキのカイリキーへの進化 79 回・こんじょうの決定 36 回（使う 20: 「おもて」12・「うら」8、使わない 16）・かがくへんかガスで使えずきぜつ 3 回・ハリケーンパンチ 105 回など）。ログ・書き出しの監査 | — | test_giovanni_games_v0_11.py |
| 前の版（v0.10 の 43ec8ba）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.11-verification.md](v0.11-verification.md)（`python3 tools/compare_engine_versions.py --base 43ec8ba`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（サカキのカイリキーの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario giovanni --scenario giovanni_mixed`（小さな実行はテストに含む）。結果は [v0.11-verification.md](v0.11-verification.md) |
| ベンチのサカキのカイリキーへの決定・特殊状態で使えずにきぜつ・どくのきぜつ | 規定は確かめた（G7・G8・G25〜G27）が、対応カードにベンチにダメージを与えるワザがないので、ベンチは自然な対戦では起こらない（0 回）。盤面を直接作ったテストと関数で確かめた。特殊状態・どくは 100 局の自然な対戦では 0 回で、ストレス実行では起こった（特殊状態 2 回・どく 10 回） |
| 同じきぜつの判定でこんじょうを使えるポケモンが 2 匹以上 | 対応カードで起こらない（G40）。起こったらエンジンの不具合として止める（`RuntimeError`） |

### 未実装

- こんじょうのほかのきぜつを防ぐ効果（きあいのハチマキ（ネオ。2000.02.14 版の範囲の外））・きぜつしたときに使える特殊能力（R団のファイヤーの［ふしちょう］）、ポケモンチェックのきぜつ・特殊能力のダメージによるきぜつで使える効果、ベンチ・複数のポケモンにダメージを与えるワザ（[architecture-v0.11.md](architecture-v0.11.md) 16 章）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードは 1 件（`UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT`。G37）。コードのない G40（2 匹以上の順番）。v0.10 までの 15 件のコードと、コードのない T27・C34/C35 は変えていない（R13・T19b・H4・C18 を含む）。未解決の裁定は 19 件（コードのある 16 件）。
- 実装上の仮定: 決定の形（選べるものはそのポケモンの番号 1 つ・選ばない = 使わない・`context`）、ログの形（`ko_prevention_declined`・`ko_prevention_declared`・`ko_prevented`・`ko_prevention_failed`）、ワザ 1 回の中だけの記録（`AttackUse.ko_prevention_able`）、`UsePokemonPower` を拒否するコード（`POWER_NOT_USABLE_NOW`）。
- SUPPORTED: 宣言する特殊能力で任意（G1・G10）、使う時点（G2・G12・G32・G42）、「はんげき」のダメージは当たらない（G5）、場所（G8）、回数（G9・G24）、2 度決めない（G14）、コインを投げるプレイヤー（G15）、いちばん上のカードの HP（G20）、ダメージを受けたことは成立する（G22）、どくは使える（G28）、同時のきぜつ（G38）、いちかばちかの自分への 100 の計算（L8）・「うら」のときの「とうめい」「はんげき」（L9）・「ダメージを受けない」相手へのいちかばちか（L10）。
- 当時の公式の Q&A・訂正は見つけられなかった（[guts-v0.11.md](guts-v0.11.md) 1 章）。

## v0.12 で加えたもの（ふしちょう・ほのおのかべと R団のファイヤー）

R団のファイヤー（PMCG5-020）のポケモンパワー「ふしちょう」とワザ「ほのおのかべ」を加えました（[アーキテクチャ](architecture-v0.12.md)）。原典の照合と裁定は [phoenix-v0.12.md](phoenix-v0.12.md)（P1〜P35）と [rocket-moltres-v0.12.md](rocket-moltres-v0.12.md)（カードの照合・W1〜W30）、きぜつしたあとに使う特殊能力の仕組みは [post-knockout-powers-v0.12.md](post-knockout-powers-v0.12.md)、番をまたいではたらくワザの効果は [temporary-attack-effects-v0.12.md](temporary-attack-effects-v0.12.md)、確かめた結果は [v0.12-verification.md](v0.12-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 「ふしちょう」は使用を宣言する特殊能力で、使うかは持ち主が決める（任意）。このカードが「きぜつ」したときにしか使えず、場にいるときの `UsePokemonPower` は `POWER_NOT_USABLE_NOW` | p.82、p.311、p.323（P1〜P3） | test_phoenix_v0_12.py `RegistrationTest`・`OfferTest` |
| 使うかの決定（`post_knockout_power`。選ぶ数 0〜1。選べるものはトラッシュのそのカード）を、きぜつの処理（トラッシュ）・サイド・勝ち負けの判定のあと、対戦が続くときだけ、バトル場に出す前に出す（正規化した順番）。対戦が終わるなら決めさせない。答えのあとは同じきぜつで 2 度決めない | p.82、p.311、p.323〜p.325（P4・P12・P20・P21・P27〜P30） | `OfferTest`・`GameEndTest` |
| 使ったら、このカード（同じ uid）だけをトラッシュから手札に加え、相手に見せる。ついていたエネルギー・トレーナーはトラッシュに残る。相手はサイドを取る。手札にもどったカードはダメージ・特殊状態・持続する効果を持たず、持ち主の番にふつうにベンチに出せる | p.82、p.322、p.323（P22〜P26・P31） | `OfferTest` |
| きぜつの原因を問わない（相手のワザ・自分のワザ・相手の「はんげき」・ポケモンチェックのどく）。ダメージスワップではきぜつしない。場所の制限はない | p.82、p.153、p.323（P5〜P11） | `CauseTest` |
| ねむり・マヒ・こんらんのまま「きぜつ」するときは使えない（どくは関係しない）。かがくへんかガスがはたらいていれば使えない（v0.8 の判定を使う）。どちらもきぜつの処理（トラッシュ）の前に求める | p.82、p.48、p.322（P13〜P18） | `SpecialConditionTest`・`GasTest` |
| 「ほのおのかべ」: 相手に 40 のあと、自分に「次の相手の番」にはたらく持続する効果（`Retaliation`）。相手へのダメージを与えたかに関わらず与える。次の相手の番の終わりに消える。ベンチにもどる・きぜつで消え、復活しない | p.82、p.89、p.322（W1〜W10・W27・W28） | test_rocket_moltres_v0_12.py `EffectCreationTest`・`KnockOutTest` |
| 次の相手の番、相手のワザによるダメージ（最終ダメージ > 0）を受けたとき、ダメージを与えた相手の対戦ポケモンに 10。R団のファイヤーのワザによるダメージ（弱点・抵抗力・ディフェンダー・「とうめい」を計算する）。受けたカイリキーの「はんげき」がはたらき、連鎖しない。かがくへんかガス・特殊状態で止まらない。与えるのは相手のワザのダメージの処理のあと・ダメージ以外の効果の前 | p.82、p.89、p.321（W11〜W21） | `TriggerTest` |
| R団のファイヤーがそのダメージできぜつしても与える。ワザを使ったポケモンが自分へのダメージですでに HP 以上なら与えない。「ほのおのかべ」できぜつしたワザを使ったポケモンの回復は処理せず、相手への効果（ふきとばし）は処理する。「ほのおのかべ」のダメージで HP 以上になった番のプレイヤーのサカキのカイリキーは「こんじょう」を使える（テスト専用の効果で確かめる） | p.82、p.89、p.309（W22・W23・W26・W29） | `KnockOutTest` |
| 両方がきぜつしうる場合は、ワザの宣言の前に止める（W24。v0.246 から、同じきぜつの判定でほかの効果がはたらく場合だけ止め、ほかは同じきぜつの処理で扱う） | p.324（W24） | `RetaliationDoubleKnockoutBoundaryTest`・`CoinIndependenceTest` |
| 受け付けるか・拒否のコードがコインの結果で変わらない（「ほのおのかべ」を加えた。効果がはたらく R団のファイヤーへの、対応カードのすべてのワザ） | p.309 | `CoinIndependenceTest`（test_effect_preflight_v0_3d.py・test_rocket_moltres_v0_12.py） |
| 決定を待つ状態・効果のある状態の保存（pickle・deepcopy・clone）と再開で同じ結果。拒否・不正な答えで状態・乱数・ログは変わらない。書き出しは形式 9（形式 1〜7 は効果があれば、形式 1 は決定があれば `ValueError`） | — | `AtomicityAndSaveTest`・`SaveRestoreAndInvariantTest`・test_moltres_games_v0_12.py `test_replay_and_save_restore_at_the_decision` |
| 不変条件: 「ふしちょう」の決定・候補（カードが持ち主のトラッシュにあり、直前のきぜつのカード、登録、ガス）、「ほのおのかべ」の効果（発生源・番・期限・置き場所・登録のワザと量） | — | `test_invariants_reject_a_broken_decision`・`test_invariants` |
| ログの監査で、「ふしちょう」の答え・時点・回収と、「ほのおのかべ」の効果・返すダメージ・期限を確かめる。ログを 16 種類書きかえて、それぞれを見つける | p.82、p.89 | test_moltres_games_v0_12.py `LogAuditMoltresTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（100 局。R団のファイヤーのきぜつ 79 回: 決定 32（使う 21・使わない 11）・特殊状態で使えない 34・ガスで使えない 4・対戦の終わりで決めさせない 9。手札にもどしたカードを再び場に出した 19 回。ほのおのかべ 199 回・効果 198（期限で消えた 170・きぜつで消えた 2・対戦の終わりに残った 26）・はたらいた 27・ダメージ 17 件（合計 220）・「とうめい」で受けなかった 10・きぜつさせた 6 など）。ログ・書き出しの監査 | — | test_moltres_games_v0_12.py |
| 前の版（v0.11 の 8bd1e5b）との比較（8 組・50 局・11,377 手。食い違い 0） | — | [v0.12-verification.md](v0.12-verification.md)（`python3 tools/compare_engine_versions.py --base 8bd1e5b`） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（R団のファイヤーの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario moltres --scenario moltres_mixed`（小さな実行はテストに含む）。結果は [v0.12-verification.md](v0.12-verification.md) |
| ベンチの R団のファイヤーのきぜつ・自分のワザの自分へのダメージによるきぜつ | 規定は確かめた（P6・P11）が、対応カードにベンチにダメージを与えるワザがなく、R団のファイヤーに自分へのダメージのワザはないので、自然な対戦では起こらない。関数とテスト専用の効果で確かめた |
| 「ほのおのかべ」の抵抗力・プラスパワー・番のプレイヤーの「こんじょう」 | 対応カードに炎の抵抗力を持つポケモンがない（テスト専用の記録で確かめた）。R団のファイヤーにプラスパワーがついている相手の番はない。番のプレイヤーの「こんじょう」は W24 が先に止める（テスト専用の効果で確かめた） |
| ガスの発生源もいっしょにきぜつ（P19）・「ふしちょう」の候補が 2 つ以上（P32）・1 つのワザで「はんげき」と「ほのおのかべ」が合わせて 2 つ以上 | 対応カードで起こらない。起こったらエンジンの不具合として止める（`RuntimeError`） |

### 未実装

- 「ふしちょう」のほかのきぜつしたときに使える特殊能力、「ほのおのかべ」のほかの相手の番ではたらくワザの効果（わるいカメールの「こうらがえし」など）、相手に与える持続する効果（すなかけ・からまるいと）、ベンチ・複数のポケモンにダメージを与えるワザ（[architecture-v0.12.md](architecture-v0.12.md) 16 章）

### 原典未確認・未解決

- 新しい `UNRESOLVED_…` のコードは 1 件（`UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT`。W24）。コードのない P19（ガスの発生源もいっしょにきぜつ）・P32（候補が 2 つ以上）。v0.11 までの 16 件のコードと、コードのない T27・C34/C35・G40 は変えていない（R13・T19b・H4・C18・G37 を含む）。未解決の裁定は 22 件（コードのある 17 件）。
- 原典で順番が決まらないが結果が変わらないので止めずに正規化したもの: 「ふしちょう」とサイド・バトル場に出す・勝ち負けの順番（P27・P28・P30。[post-knockout-powers-v0.12.md](post-knockout-powers-v0.12.md) 3 章）。未解決の件数には数えていない（v0.2f のサイドを取る順番と同じ扱い）。
- 実装上の仮定: 決定の形（選べるものはトラッシュのそのカード 1 枚・選ばない = 使わない・`context`）、ログの形（`post_knockout_power_declined`・`post_knockout_power_declared`・`return_to_hand`・`retaliation`・`retaliation_skipped`・`persistent_effect_skipped`）、候補の情報（持ち主・uid・カード id・パワーの位置）、持続する効果の値（`Retaliation`）、ワザ 1 回の中だけの記録（`AttackUse.retaliations`）。
- SUPPORTED: 宣言する特殊能力で任意（P1・P2）、原因を問わない（P6・P8・P9）、場所（P11）、回数（P12）、どくは使える（P16）、再び場に出せる（P26）、効果の終わる時点（W5）、ワザの説明によるダメージ（W12）、プラスパワー・ディフェンダー（W17）、「とうめい」（W19）、「はんげき」との関係（W20）、与える時点（W21）、きぜつしたワザを使ったポケモン（W23）、番のプレイヤーの「こんじょう」（W26）、相手にダメージを与えなくても効果を与える（W28）、「はんげき」で HP 以上なら効果を与えない（W29）。
- 当時の公式の Q&A・訂正は見つけられなかった（[phoenix-v0.12.md](phoenix-v0.12.md) 1 章）。

## v0.13 で加えたもの（こうらがえし・おうふくびんたとわるいカメール・第4弾のゼニガメ）

わるいカメール（PMCG4-021）のワザ「こうらがえし」「おうふくびんた」と、進化元の第4弾のゼニガメ（PMCG4-018）の「こうらアタック」を加えました（[アーキテクチャ](architecture-v0.13.md)）。原典の照合と裁定は [shell-attack-v0.13.md](shell-attack-v0.13.md)（S1〜S49）、カードの照合は [dark-wartortle-v0.13.md](dark-wartortle-v0.13.md)、量が受けたダメージで決まる効果の仕組みは [variable-retaliation-v0.13.md](variable-retaliation-v0.13.md)、確かめた結果は [v0.13-verification.md](v0.13-verification.md) です。

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 第4弾のゼニガメ（こうらアタック 20）・わるいカメール（おうふくびんた・こうらがえし）を使える。「ゼニガメから進化」は名前で決まり、第4弾・第1弾のどちらのゼニガメからも進化できる（デッキでは合わせて 4 枚まで） | p.88、p.89、p.308、p.310（S43・S44） | test_shell_attack_v0_13.py `RegistrationTest` |
| おうふくびんた: コイン 2 枚の「おもて」の数 × 10（既存の `CoinFlipDamage`） | p.89（S42） | `EffectCreationTest.test_doubleslap` |
| こうらがえし: ダメージなし・コインなし。自分に、次の相手の番にはたらく持続する効果（`Retaliation`、`basis` `received_damage`）。次の相手の番の終わりに消える。ベンチにもどる・きぜつで消え、復活しない。特殊状態・かがくへんかガスで止まらない | p.89、p.322、p.323（S1〜S4・S26〜S33） | `EffectCreationTest`・`RemovalAndChainTest`・`InteractionTest` |
| 次の相手の番、相手のワザによるダメージ（最終ダメージ > 0）を受けたとき、受けたダメージ（最終ダメージ。HP で上限をつけない）と同じ量を基本となるダメージにして、ダメージを与えたポケモンに返す。元のワザの基本となるダメージではない。わるいカメールがきぜつしても返す | p.89、p.279、p.321（S5・S9〜S19） | `ReceivedDamageTest` |
| 返すダメージは「こうらがえし」のワザによるダメージ（弱点・抵抗力・ディフェンダー・「とうめい」を計算する。受けたカイリキーの「はんげき」がはたらき、連鎖しない） | p.89、p.160、p.192、p.321「8」（S20〜S25・S45） | `ReturnDamageTest`・`RemovalAndChainTest` |
| 返すのは相手のワザのダメージの処理のあと・ダメージ以外の効果の前。ワザを使ったポケモンが返すダメージで HP 以上なら、そのポケモン自身への効果（メガドレインの回復・ほのおのかべの効果）は処理せず、相手への効果（ふきとばし）は処理する。ダメージ以外の効果は返さない | p.89（スターブーメラン・ふきとばしの例）、p.309（S34・S35・S38・S40・S41） | `OrderTest`・`StarBoomerangMockTest`（テスト専用の模擬のワザ） |
| 両方がきぜつしうる場合は、ワザの宣言の前に止める（S37。W24 と同じコード。v0.246 から、同じきぜつの判定でほかの効果がはたらく場合だけ止め、ほかは同じきぜつの処理で扱う） | p.324（S37） | `DoubleKnockOutTest`・`CoinIndependenceTest`（test_effect_preflight_v0_3d.py） |
| 「ほのおのかべ」（固定の量 10）は v0.12 と同じ値・ログ・書き出し | p.82 | test_rocket_moltres_v0_12.py・`test_fire_wall_and_shell_attack_in_turn`・v0.12 の自然な対戦の固定値 |
| 効果のある状態の保存（pickle・deepcopy・clone）と再開で同じ結果。拒否で状態・乱数・ログは変わらない。書き出しは形式 9（種類 `retaliation_received_damage`。形式 1〜7 は効果があれば `ValueError`） | — | `SaveRestoreAndInvariantTest`・`AtomicityTest`・test_dark_wartortle_games_v0_13.py |
| 不変条件: 効果の決め方・ワザの位置・量が登録（`retaliation_terms`）と合う | — | `test_invariants` |
| ログの監査で、受けたダメージ・基本となるダメージ・効果の種類を確かめる。ログを 16 種類書きかえて、それぞれを見つける | p.89、p.321 | test_dark_wartortle_games_v0_13.py `LogAuditShellAttackTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（100 局。99 局は勝敗が決まり、1 局は対戦準備の既存の未解決の裁定で止まった）。わるいカメールへの進化 202、おうふくびんた 334、こうらがえし 409、効果がはたらいた 151（返したダメージ 143・「とうめい」で受けなかった 8。受けたダメージの合計 2480・返したダメージの合計 2580）、S37 で止めたワザ 34 | — | test_dark_wartortle_games_v0_13.py |
| 前の版（v0.12 の b8054af）との比較（8 組・50 局・11,377 手。食い違い 0）。R団のファイヤーの自然な対戦 100 局・12,266 手を v0.12 と v0.13 で再生して、手ごとの状態（形式 9）・乱数が同じ | — | [v0.13-verification.md](v0.13-verification.md) |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 大規模なストレス実行（わるいカメールの組を含む） | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario wartortle --scenario wartortle_mixed`。結果は [v0.13-verification.md](v0.13-verification.md) |
| 受ける側の抵抗力（S12）・返すダメージの受ける側の抵抗力（S22） | 対応カードに、わるいカメールの抵抗力・水の抵抗力を持つポケモンがない（テスト専用の記録で確かめた） |
| 番のプレイヤーの「こんじょう」（S46） | ハリケーンパンチは S37 で必ず止まるので、自然な対戦では起こらない（テスト専用の効果で確かめた） |
| 進化・にげる・ポケモンいれかえで効果が消える（S28）・手札や山札にもどる（S30） | 効果を持つ間に持ち主の番は来ないので起こらない。共通の関数を直接呼んで確かめた |
| 1 つのワザで 2 回以上ダメージを受ける（S7）・連鎖（S45） | 対応カード・番の進み方で起こらない。起こったらエンジンの不具合として止める（`RuntimeError`。テスト専用の効果・壊した盤面で確かめた） |

### 未実装

- わるいカメックス、カスミのヒトデマン（スターブーメラン。テスト専用の模擬のワザで順番だけを確かめた）、R団のエビワラー（クロスカウンター）、ほかの相手の番ではたらくワザの効果、相手に与える持続する効果（すなかけ・からまるいと）、ベンチ・複数のポケモンにダメージを与えるワザ（[architecture-v0.13.md](architecture-v0.13.md) 16 章）

### 原典未確認・未解決

- 新しい未解決の裁定・`UNRESOLVED_…` のコードはない。S37 は W24（`UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT`）と、S7 は C34/C35 と同じ問いとして扱った。未解決の裁定は 22 件（コードのある 17 件）のまま。
- 実装上の仮定: 効果の決め方の値（`basis`）・種類の名前（`retaliation_received_damage`）、受けたダメージをワザ 1 回の中の値にすること（`PendingRetaliation.received`）、ログの形（`retaliation` の `basis`・`received_damage`）、期限とついているトレーナーのトラッシュの前後（S33）。
- SUPPORTED: 受けたダメージに抵抗力・プラスパワー・ディフェンダーを含む（S12〜S14）、返すダメージの抵抗力・ディフェンダー・「とうめい」・「はんげき」（S22〜S25）、返すダメージできぜつしたワザを使ったポケモンへの効果の一般化（S35）・相手への効果（S40）、番のプレイヤーの「こんじょう」（S46）、特殊状態のわるいカメールも返す（S47）。
- 当時の公式の Q&A・訂正は見つけられなかった（[shell-attack-v0.13.md](shell-attack-v0.13.md) 9 章）。

## v0.14 で確かめたこと（汎用のイベント・効果の解決の試作）

v0.14 は、本番のエンジン（`kyuura_engine/`。版 0.13.0）を変えずに、カード効果ごとの専用の処理を汎用のイベント・効果の解決の仕組みに移すのが適切かを、本番の外（`experiments/event_kernel/`）の動くプロトタイプで確かめた版です（[現行の分析](event-architecture-audit-v0.14.md)、[設計案の比較](event-architecture-options-v0.14.md)、[イベントモデル](event-model-v0.14.md)、[検証](event-prototype-verification-v0.14.md)、[移行計画](event-migration-plan-v0.14.md)）。対応するカード・ルール・裁定・未解決の事項は v0.13 と同じです。

### 確かめたこと

| 項目 | 結果 | テスト・道具 |
|---|---|---|
| プロトタイプ（ワザ・番の終わり・きぜつのあとの決定を処理）と v0.13 の、1 歩ごとの状態（形式 9 の全体）・乱数・拒否のコードの比較 | 食い違い 0（対戦のテストの方針 23 × 100 seed を 2 つの先読みで、ストレス実行 26 組、交互の状態） | tests/test_event_kernel_games_v0_14.py・`tools/event_kernel_compare.py` |
| とうめい・はんげき・こんじょう・ふしちょう・こうらがえし・ほのおのかべ・かたまる・かがくへんかガス（特殊状態・発生源・ダメージの分類を含む） | v0.13 と同じ。共通の仕組み（窓・枠・対応表）が候補・順番を決めたことを解決の記録で確かめた | tests/test_event_kernel_v0_14.py |
| 原典で決められない場合（7 つのコード） | 共通の先読みが、v0.13 の止める関数を使わずに同じコードで止めた | `UnresolvedTest` |
| 本番の既存のテスト | 本番を変えていないので、そのまま通る（v0.14 のテストと合わせて 1,731 件。Python 3.11・3.12・3.13） | `python3 -m unittest` |

### 未実装（プロトタイプ）

- ベンチへのダメージ・複数のポケモンへのダメージ・窓の中の決定、トレーナー・宣言して使う特殊能力などほかのコマンド（v0.13 のエンジンに渡す）。
- 本番への組み込み（v0.15 以降。移行計画の結論は PARTIAL）。

## v0.15 で変えたこと（解決の基盤の本番への統合）

v0.15 は、v0.14 のプロトタイプを本番の内部の部品（`kyuura_engine/resolution/`）にし、ワザ・番の終わり・きぜつのあとの決定の解決を、標準でこの基盤（経路 `KERNEL`）で処理するようにした版です（版 0.15.0）。対応するカード・ルール・裁定・未解決の事項（エンジンが止める `UNRESOLVED_…` 17 件・未解決の裁定 22 件）・書き出しの形式 9 は v0.13 と同じです（[依存の整理](integration-dependencies-v0.15a.md)、[統合](kernel-integration-v0.15b.md)、[先読み](preflight-optimization-v0.15c.md)、[検証と切り替え](event-integration-verification-v0.15d.md)）。

| 項目 | 状況 | 文書・テスト |
|---|---|---|
| 公開の `apply_command(state, command)` | 呼び方・約束は同じ。標準の経路は `KERNEL`（v0.15d から）。経路を選ぶ内部の入口は `engine.apply_command_via` | tests/test_kernel_integration_v0_15.py |
| 経路 `KERNEL` が受け持つコマンド | ワザ（実装の型が要素の並びの対応表にあるもの）・番の終わり・再開先が `attack`・`knock_out`・`post_knockout`・`take_prize`・`promote_active` の決定への答え。ほかは v0.13 の処理 | [統合](kernel-integration-v0.15b.md) 3 章 |
| v0.13 の経路（`LEGACY`） | 残している（比べる基準。v0.16 で外す候補） | [統合](kernel-integration-v0.15b.md) 4 章 |
| 原典で決められない場合 | 止める条件・コード・理由の文は v0.13 と同じ（理由の文を `effects` の共通の関数にした） | [統合](kernel-integration-v0.15b.md) 5 章 |
| 宣言の前の先読み | 実際の処理を先に行い、試していない結果だけを試す（`derived`）。決定のすべての答えを試す。上限 4,096 | [先読み](preflight-optimization-v0.15c.md) |
| 固定した v0.13 との比較 | 2,560 対戦・350,533 歩を別のプロセスで比べ、経路 `LEGACY`・`KERNEL`（3 つの先読み）のどれも食い違い 0（受け付けたか・例外の種類とコードと理由の文・形式 9 の全体・保存と復元） | [検証と切り替え](event-integration-verification-v0.15d.md) 3 章 |
| 解決の基盤の独立した不変条件・変異試験 | 12 の不変条件を対戦の 1 歩ごとに確かめた。20 の変異をすべて見つけた | tests/test_kernel_invariants_v0_15.py、[検証と切り替え](event-integration-verification-v0.15d.md) 4・5 章 |
| 性能 | 固定した v0.13 の 1.32 倍（解決の基盤が受け持つコマンド全体）・1.48 倍（受け付けたワザ）。同じ機械・同じ Python・3 回の中央値 | [先読み](preflight-optimization-v0.15c.md) 5 章、[検証と切り替え](event-integration-verification-v0.15d.md) 7 章 |

### 見つけた事項

- v0.13 の `WRONG_PHASE` の理由の文（決定への答えの段階の違い）は、`frozenset` の並びで書くので、プロセスごと（文字列のハッシュの乱数化）に段階の並びが変わる。状態・ログ・乱数には影響しない。エンジンは変えていない（v0.16 への提案。[統合](kernel-integration-v0.15b.md) 7 章）。
- v0.14 の先読みは、エナジーへんかんの答えを枚数ごとの代表だけで試していた。v0.15c で、すべての答えを試すようにした（今の対応カードでは結果は同じ）。

## v0.16 で変えたこと（旧経路の撤去と解決の基盤の一本化）

v0.16 は、v0.13 のワザの解決の経路を外し、ワザ・番の終わり・きぜつのあとの決定の解決を、解決の基盤（`kyuura_engine/resolution/`）だけで処理するようにした版です（版 0.16.0）。対応するカード・ルール・裁定・未解決の事項（エンジンが止める `UNRESOLVED_…` 17 件・未解決の裁定 22 件）・書き出しの形式 9・ログ・乱数の使い方は v0.13・v0.15 と同じです（[監査](legacy-removal-audit-v0.16a.md)、[撤去](kernel-consolidation-v0.16b.md)、[先読み](preflight-consolidation-v0.16c.md)、[テストの移行](legacy-test-migration-v0.16d.md)、[最終監査](kernel-consolidation-verification-v0.16e.md)）。

| 項目 | 状況 | 文書・テスト |
|---|---|---|
| 公開の `apply_command(state, command)` | 呼び方・約束は同じ。経路（`Route`・`apply_command_via`）はない。解決の設定（先読みの方法）を選ぶ内部の入口は `engine.apply_command_with`・`apply_command_traced` | tests/test_kernel_integration_v0_15.py の `EntryTest` |
| 解決の基盤が処理するコマンド | ワザ・番の終わり（`resolution.COMMANDS`）と、再開先が `attack`・`knock_out`・`post_knockout`・`take_prize`・`promote_active` の決定への答え（`resolution.RESUMES`）。トレーナーの決定と範囲外のコマンドは engine.py | [撤去](kernel-consolidation-v0.16b.md) 4 章 |
| v0.13 の約束で書いたワザの実装（`AttackEffect.resolve`・`resume`） | 解決の基盤の枠の中のアダプタ（`resolution/contract.py`）で処理する。どちらも持たない実装は `UNSUPPORTED_ATTACK` で拒否（効果のないワザにしない）。製品の 24 種類は要素の並び | tests/test_contract_adapter_v0_16.py、[撤去](kernel-consolidation-v0.16b.md) 3 章 |
| v0.13 の止める関数 | 限定的な互換の部品 `resolution/v013_checks.py` の 3 つの使い道（アダプタ・上限を超えたとき・比べる方法 `legacy`）だけ | tests/test_preflight_consolidation_v0_16c.py、[先読み](preflight-consolidation-v0.16c.md) |
| 先読みの上限 | 4,096。`derived` も実際の処理の結果を数える（v0.15c はちょうど 4,097 通りのコインだけの木を受け付けていた。v0.16c で直した。製品のカードでは起こらない） | [先読み](preflight-consolidation-v0.16c.md) 4 章 |
| `WRONG_PHASE`（決定への答え）の理由の文 | 段階の並びを決まった順番にした（v0.15 まではプロセスごとに変わっていた） | tests/test_wrong_phase_message_v0_16d.py、[テストの移行](legacy-test-migration-v0.16d.md) 5 章 |
| 実験用の互換の層（`experiments/`） | 外した | [テストの移行](legacy-test-migration-v0.16d.md) 4 章 |
| 固定した v0.13・v0.15 との比較 | 2,560 対戦・350,533 歩を別のプロセスで比べ、どちらとも食い違い 0（許した差は `WRONG_PHASE` の段階の並び 202 件だけ） | [最終監査](kernel-consolidation-verification-v0.16e.md) 3 章 |
| 性能 | 固定した v0.13 の 1.28 倍（解決の基盤が受け持つコマンド全体）・1.46 倍（受け付けたワザ）。v0.15 より 7〜8% 速い | [最終監査](kernel-consolidation-verification-v0.16e.md) 6 章 |

### 見つけた事項

- v0.15c の先読み `derived` は、結果がちょうど 4,097 通りのコインだけの木で、実際の処理の結果を上限に数えず受け付けていた（`derived_full` は拒否）。v0.16c で直した（製品のカードのコインだけの木は 64 通り以下で起こらない）。
- 移したテストのうち 1 件（じこさいせいの K3）は、v0.16b〜v0.16c のあいだ、解決の基盤の枠の外の誤りで通っていて、K3 を確かめていなかった。v0.16d で直した（[テストの移行](legacy-test-migration-v0.16d.md) 7 章）。

## v0.17 で加えたもの（実カードによる解決の基盤の拡張性の実証）

v0.17 は、実際のカードを解決の基盤に加えて、拡張性を確かめた版です（版 0.17.0）。

- [カードの選定](card-selection-v0.17a.md)
- [既存の要素だけのカード](card-implementation-v0.17a.md)
- [R団のカビゴン](rocket-snorlax-v0.17b.md)
- [キョウのベトベトンの設計の検証](kogas-muk-event-design-v0.17c.md)
- [拡張性の検証](card-extensibility-verification-v0.17d.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| モンジャラ（PMCG1-007。しめつける 20・コインが「おもて」ならマヒ、どくのこな 20・どく）を、既存の実装の型の登録だけで使える | p.55 | test_existing_elements_v0_17a.py `TangelaTest` |
| サカキのニャース（PMCG6-063。ねこノミ・ダメージなし・コインが「おもて」ならこんらん、ねこキック 30）を、既存の要素の新しい並びで使える | p.229 | `GiovannisMeowthTest` |
| R団のカビゴン（PMCG6-073）の［わるいねぞう］: ねむり状態で相手のワザによるダメージ（最終ダメージ > 0）を受けたとき、それによってきぜつしても、ダメージを与えたポケモンに 20（特殊能力によるダメージ。宣言しない）。ねむりでなければはたらかない。かがくへんかガスで消える | p.245（Z1〜Z20） | test_rocket_snorlax_v0_17b.py `RestlessSleepTest` |
| R団のカビゴンのたおれこむ: 20 のあと、自分をねむり状態に（自分への効果も「とうめい」を評価。ねむりにする前に自分が HP 以上なら飛ばす） | p.245・p.155（Z21〜Z30） | `TumbleTest` |
| R団のカビゴンがワザのダメージで、ワザを使ったポケモンが 20 で、そろってきぜつしうる場合は、宣言の前に止める（C18 と同じコード。v0.243 から、勝ちの条件を満たすのが片方だけなら止めない。v0.244 から、どちらも満たさない場合も止めない。v0.245 から、双方が満たす場合も止めず、勝ち負けを `judge.decide` で決める。同じきぜつの判定でほかの効果がはたらく場合だけ止める） | p.324（Z13） | `test_double_knock_out_stops_before_the_attack` |
| 「ダメージを与えた後」の効果で、ダメージを与えなかったときは宣言の前に止める（Z23。どの先読みの方法でも、コインの結果によらない） | p.155・p.245・p.309・p.319〜p.321 | `test_no_damage_stops_before_the_attack`・`test_no_damage_stops_in_every_preflight_mode`・test_unresolved_boundaries_v0_4e.py `EffectAfterNoDamageBoundaryTest` |
| 60 枚のデッキで、正式な開始から勝敗まで（モンジャラ・サカキのニャース 80 局、R団のカビゴン 80 局）。不変条件・ログの監査・書き出しの監査・乱数はコインだけ・同じ操作の列で同じ結果・保存と再開。固定値 2 局 | — | `NaturalGamesTest`・`GoldenGameTest`（2 つのファイル） |
| 固定した v0.16 との比較（既存のカードの対戦 2,560・350,533 歩。標準と比べる方法 `legacy` の両方）で食い違い 0 | — | [拡張性の検証](card-extensibility-verification-v0.17d.md) 3 章 |
| 変異試験 46 / 46、解決の基盤の不変条件の掃引 60,093 歩で失敗 0、ストレス実行 1,120 対戦で内部の誤り 0 | — | 同 5 章・6 章 |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| ストレス実行の組 `snorlax`・`snorlax_mixed` | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario snorlax --scenario snorlax_mixed` |
| ［わるいねぞう］の 20 の弱点・抵抗力（Z9） | v0.17b の時点では無色の弱点・抵抗力のカードがなく起こらなかった。v0.90 からドーブルの「ペイント」の色マーカーで R団のカビゴンが無色でなくなり、今のカードでも計算するかで量が違う盤面がある。v0.242 から弱点・抵抗力を計算しない（[v0.242](power-damage-weakness-resistance-v0.242.md)）。解決の基盤の比べは、効果の型の値を偽にしたテストで確かめる |
| ねむりにする前に自分が HP 以上でこんじょうを使える場合（Z22） | 今のカードでは起こらない。コードのない問いで止める |

### 未実装

- キョウのベトベトン（PMCG6-023）の［だつりょくえき］と、ワザ「ヘドロのうず」。
  - 宣言する特殊能力か・処理する時点が原典で決まらず、今の解決の基盤はダメージの要素のあとの窓の中で決定を出して続けられないので、実装を延期した（DEFER）。
  - カードは分類で拒否する。延期を解く条件は [kogas-muk-event-design-v0.17c.md](kogas-muk-event-design-v0.17c.md) 6 章。
- ナツメのヤドン（ぐうたらこうげき。たおれこむと同じ文面）などは加えていない（v0.18c で加えた）。

### 原典未確認・未解決

- 新しい未解決の裁定は 2 件（Z9・Z23）で、合わせて 24 件。新しいコードは `UNRESOLVED_EFFECT_AFTER_NO_DAMAGE` の 1 件で、合わせて 18 件。
- Z13 は C18、Z18 は C34/C35、Z22 の自分への効果は G37、Z29 は v0.3b と同じ問いで、新しい裁定にしていない。v0.16 までの未解決は削除・緩和していない。
- だつりょくえきの未解決（DR1・DR6・DR8・DR13・DR18）は、カードが未対応なので、エンジンの止める処理はない（延期の理由）。

### 見つけた事項

- 比べる方法 `legacy`（v0.13 の止める関数の先読み）は、v0.17 から加えた `VERIFIED` にない型にも v0.13 の止める関数を使っていた。そのため、たおれこむを「とうめい」のゴーストに使う歩で、コインが「うら」なら受け付けていた（Z23 を知らない）。
- v0.17d で、`legacy` が v0.13 の止める関数を使うのを `VERIFIED` の型だけにした。公開の `apply_command`（標準の先読み）は影響を受けていない（[拡張性の検証](card-extensibility-verification-v0.17d.md) 6.4 章）。


## 2026-10-15: 照合済みの記録の再利用（版は 0.18.0 のまま）

実装（`engine.py`・`resolution/`・公開の API・書き出しの形式・カードの写し）は変えていません。原典を同じ範囲で読み直さないための手順を `CLAUDE.md` に書き、エンジンの照合の記録のうち kyuura に記録のなかった 34 枚・最新の説明 34 件を kyuura に記録して、研究の基準を kyuura `3f34908` に上げました（[照合済みの記録の再利用](verified-record-reuse.md)）。

| 項目 | 根拠 | テスト |
|---|---|---|
| 研究の基準 kyuura `3f34908`。最新の説明のある登録を 4 つの区分（LD- 25・CC- に記録 28・CC- はあるが文面を照合していない 1・記録なし 0）に、照合の記録を CC- 62 枚に対応づける | kyuura `data/sidecar/`（`3f34908`） | test_research_links_v0_18e.py |
| kyuura の取り込んだ記録のページ・確認日がエンジンの照合の記録と同じこと、CC- に記録した最新の説明の文面がエンジンの最新の説明と同じこと | 同上 | `scripts/check_research_links.py`（test_research_links_v0_18e.py） |

- 原典を読み直した項目はない。既存の記録で決まらない項目（ドードーのみだれづきの印刷の文面・トレーナーの最新の説明の形式・ヒトカゲのひのこの図版・v0.1 のたねポケモンの名前と段階・基本エネルギー）は [照合済みの記録の再利用](verified-record-reuse.md) 5 章。
- 未解決の裁定 24 件・停止コード 18 件・分類の違い 17 件は変えていない。

## v0.18 で変えたこと（研究データとの同期と解決の基盤の次の段階）

v0.18 は、研究（kyuura）とエンジンが同じ出典・裁定を追跡できるようにした版です（版 0.18.0）。

- [研究データとの照合](research-alignment-v0.18a.md)
- [未解決の裁定の再調査](unresolved-research-v0.18b.md)
- [解決の基盤の要素の再利用（ナツメのヤドン）](kernel-reuse-v0.18c.md)
- [窓の途中の決定の設計](mid-window-decisions-v0.18d.md)
- [検証の再現性](verification-reproducibility-v0.18e.md)
- [最終の検証](v0.18-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 研究の基準 kyuura `adf9710` と、停止コード 18 件・問い・未解決の裁定・登録した最新の説明・照合の記録と kyuura の id の対応表（`research_links.json`）。エンジンの側の集合と対応表が同じ | kyuura `data/sidecar/`（研究の基準のコミット） | test_research_links_v0_18e.py |
| 対応表を kyuura の研究の基準のコミットの記録と照らす（論点の分類・未解決の一覧・分類の違い 17 件・最新の説明 20 件の文面・照合の記録・カードデータの違い） | 同上 | `scripts/check_research_links.py`（test_research_links_v0_18e.py `test_matches_the_research_commit`。../kyuura があるとき） |
| ナツメのヤドン（PMCG6-044。ぐうたらこうげき 30・ダメージを与えた後、自分をねむり）を、たおれこむと同じ実装の型の登録だけで使える。抵抗力で 0（Z23-b）・「ダメージを受けない」状態（Z23-a）・「とうめい」（Z23-c）では宣言の前に止める | p.155 | test_sabrinas_slowpoke_v0_18c.py |
| Z23 の場合ごとに止まり、理由の文が場合を書く。Z23-d が起こらない形 | p.309・p.319〜p.321・p.159・p.160 | test_unresolved_research_v0_18b.py |
| 窓の途中の決定の設計の前提（`FrameState` の項目・送る効果が残ると止まれない・決定を出す送る効果がない・キョウのベトベトンは未対応） | — | test_mid_window_decisions_v0_18d.py |
| 変異試験の定義（50 件）が今のコードにちょうど 1 か所で入り、構文として正しく、証人のテストがある | — | test_mutation_definitions_v0_18e.py |
| 正式な開始から勝敗まで（ナツメのヤドン 80 局。不変条件・ログの監査・書き出しの監査・乱数はコインだけ・保存と再開。固定値 1 局） | — | test_sabrinas_slowpoke_v0_18c.py `NaturalGamesTest`・`GoldenGameTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| ストレス実行の組 `slowpoke`・`slowpoke_mixed` | ふだんのテストでは走らせない。`python3 tools/stress_engine.py --scenario slowpoke --scenario slowpoke_mixed` |
| 変異試験の実行（`witness`・`full`） | C 段階。`python3 tools/run_mutants.py witness --jobs 3`・`full --jobs 3`（結果は [検証の再現性](verification-reproducibility-v0.18e.md) 3 章） |

### 未実装

- キョウのベトベトンの［だつりょくえき］（延期。v0.18d の結論も DEFER。v0.68 で採用の仕様で実装した）。窓の途中の決定の基盤（案 B）も入れていない。
- kyuura の論点のうち、コインの有無・順番だけが変わる 4 件（rng_only）を実装の約束として決めることは採っていない。

### 原典未確認・未解決

- 新しく確定した公式の裁定はない。Z9・Z23・DR1・DR6 は UNRESOLVED のまま（v0.18b）。未解決の裁定は 24 件、停止コードは 18 件のまま。
- Z9 の新しい材料（p.314〜p.316「カードの見かた」の弱点・抵抗力の説明）、DR1・DR6 の新しい比較の材料（p.100［にげこむ］・p.104［シェルアーマー］）を、kyuura への報告事項にした。

### 見つけた事項

- エンジンの文書の誤り 3 件（キョウのベトベターの id・ベロリンガの文面の出典・マチスのマルマインの所在）を直した（v0.18a）。
- カードの写しのコミットを研究の基準に上げると、状態が持つカードデータのコミットが変わり、固定した参照データがすべて変わる（試して確かめた）。写しのコミットと研究の基準を分けた。
- v0.17c の「宣言する特殊能力なら（c）の時点」は、p.100［にげこむ］と合わない（v0.18b 5 章。v0.17c の文書に注）。
- 両方の対戦ポケモンがねむり（`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`）は、v0.17b から自分をねむりにするワザ（たおれこむ・ぐうたらこうげき）で起こる（v0.18 のストレス実行で 2 回。処理は規定どおり）。README とこの文書の「対応カードでは起こらない」を直した（[最終の検証](v0.18-verification.md) 6.2）。

## v0.19 で加えたもの（オーキドはかせ）

v0.19 は、トレーナーのオーキドはかせ（PMCG1-077）を、照合済みの記録の再利用の手順で加えた版です（版 0.19.0）。

- [オーキドはかせ（規定と根拠・再利用した記録）](professor-oak-v0.19.md)
- [v0.19 の検証](v0.19-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| オーキドはかせ: 使ったカードを除く手札をすべてトラッシュし、その後、自分の山札の一番上から 7 枚引く（`DiscardHandAndDraw`・`zones.discard_hand`・ログ `discard_hand`）。使い終わったらトラッシュし、番は続く | p.255 の最新の説明。p.310・p.312（v0.2b の記録を再利用） | test_professor_oak_v0_19.py `ProfessorOakTest` |
| 手札がこのカードだけでも使える。山札が 7 枚未満なら引けるだけ、0 枚でも使えて負けではない。山札切れの負けは番の最初だけ | p.255 の最新の説明・解説、p.309・p.312（再利用） | 同上 |
| 同じ番に何枚でも使える（引いたオーキドはかせも使える）。手札にあるもう 1 枚はトラッシュする手札に含まれる | p.310（再利用）・p.255 | 同上 |
| カードの保存則・渡した状態を変えない・拒否で状態が変わらない（相手の番・別のトレーナーの決定を待つ間）・保存と再開 | — | 同上 |
| 正式な対戦開始から勝敗まで（v0.1 のポケモンと v0.2b のトレーナーのデッキ 41 局、v0.18c の対戦のデッキ 16 局。不変条件・ログの監査（`discard_hand` を手札・トラッシュの組み立て直しに加えた）・書き出しの監査・再生と保存と再開） | — | test_professor_oak_v0_19.py `NaturalGamesTest`・`MixedDeckGamesTest` |
| 照合の記録（p.255）・写しの組 `pool_v0_19`・研究の対応表（kyuura に記録がない照合の記録として挙げる。kyuura に記録ができたら検査が知らせる） | p.255 | test_professor_oak_v0_19.py `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 未実装

- 2002年の「サポーター適用カード」の規定（kyuura `MIX-SUPPORTER-ERRATA`。2000.02.14 版のあとの規定なので使わない）。
- 手札・トラッシュを参照する未実装のカード（p.255 の解説の例「マチスのピカチュウ」の「たいでん」など）との組み合わせ。

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはない（未解決の裁定 24 件・停止コード 18 件のまま）。
- 図版が第1弾のどの刷かは確かめていない（処理は最新の説明にしたがうので変わらない）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、オーキドはかせの照合の記録（CC-）・最新の説明（印刷の文面と違う）・p.255 のページの記録がない（[professor-oak-v0.19.md](professor-oak-v0.19.md) 5 章）。

## v0.20 で加えたもの（最初の対戦用デッキ）

v0.20 は、対応済みのカードだけで組んだ固定のデッキを 2 つ加え、利用者が選んで正式な対戦開始に渡せるようにした版です（版 0.20.0）。新しいカードの効果は加えていません。

- [最初の対戦用デッキ（使い方・各デッキの考え方・対戦の結果・次のカードの候補）](preset-decks-v0.20.md)
- [v0.20 の検証](v0.20-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 固定のデッキ（`kyuura_engine.decks`。`PRESET_DECKS`・`PresetDeck`・`preset_deck`・`preset_deck_ids`）。エビワラー・ジュゴン（`hitmonchan-dewgong`）・フシギバナ・パラセクト（`venusaur-parasect`） | p.308（構築）・p.309・p.310（進化）。既存の記録を再利用 | test_preset_decks_v0_20.py `DeckConstructionTest` |
| 60 枚・同じ名前 4 枚まで・たねポケモン・すべてのカードとワザ・特殊能力が対応済み・進化の関係・どのカードにも照合の記録がある | 同上 | 同上 |
| 読み出しの独立（呼ぶたびに新しいリスト・辞書、登録は書きかえられない）・テスト用のデッキと分ける | — | `ReadIndependenceTest` |
| 正式な開始（`new_game`）にどの組み合わせも渡せる。開始だけの例（examples/start_preset_game.py）が先攻の最初の番まで進める | p.308 | `StartGameTest` |
| 正式な対戦開始から決まった手順で対戦させる（席を入れかえて 10 局ずつ。終わり方の分類・狙った動き・不変条件・ログの監査・書き出しの監査・再現性） | — | `PresetDeckGamesTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 対戦の駆動と集計（tools/preset_deck_games.py） | 既存の統合テストの手順を再利用し、エネルギーのつけ先とオーキドはかせの使い方だけを加えた決まった手順。対戦相手の AI ではない。40 局・400 局の結果は [preset-decks-v0.20.md](preset-decks-v0.20.md) 4 章 |

### 未実装

- 人間が最後まで遊べる操作画面（GUI・Web・通信対戦）・対戦相手の AI・合法な操作の一覧を返す API。examples/start_preset_game.py は対戦の開始だけの例。
- 突風・パソコン通信・エネルギー回収・ポケモン育て屋さん（次の作業。[preset-decks-v0.20.md](preset-decks-v0.20.md) 6 章。突風は v0.21、パソコン通信は v0.22、エネルギー回収は v0.23、ポケモン育て屋さんは v0.25 で対応）。

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはない（未解決の裁定 24 件・停止コード 18 件のまま）。対戦で止まったのは既存の `UNRESOLVED_MULLIGAN_COMPENSATION`（v0.1 から。40 局中 4 局・400 局中 8 局）。

### 見つけた事項

- デッキ B（たねポケモン 8 枚）は、ベンチにポケモンがいないままバトル場のポケモンがきぜつして負ける局が多い（400 局の負け 272 のうち 204）。進化カードが余り、ワザを使わずに終える番が多い（[preset-decks-v0.20.md](preset-decks-v0.20.md) 4.3）。

## v0.21 で加えたもの（突風）

v0.21 は、トレーナーの突風（PMCG1-072）を、照合済みの記録の再利用の手順で加えた版です（版 0.21.0）。使ったプレイヤーが相手の控えポケモンを 1 匹選び、相手の対戦ポケモンと入れ替えます。

- [突風（規定と根拠・再利用した記録・kyuura への報告事項）](gust-v0.21.md)
- [v0.21 の検証](v0.21-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 突風: 使ったプレイヤーが相手のベンチのポケモンから 1 匹選び（決定 `select_pokemon`、`player` は使ったプレイヤー）、相手の対戦ポケモンと入れ替える（`SwitchOpponentWithBench`）。1 匹でも決定を出す。自分の場は関係しない | p.255 の最新の説明・解説（GW2〜GW4・GW6） | test_gust_v0_21.py `ChoiceTest`・`UsableTest` |
| 入れ替えはポケモンいれかえと共通の `effects._switch_active_with_bench`（v0.20 の `SwitchWithBench.resume` の本体をそのまま関数にした）: にげるエネルギーを払わない・ついているカード（ディフェンダーの有効期限も）・ダメージカウンター・重なり・番号はいっしょに移る・特殊状態と持続する効果（かたまる・ほのおのかべ・こうらがえし）は消える・ねむり・マヒでも入れ替える | p.311・p.322・p.325（既存の記録を再利用。GW7〜GW12） | `SwitchedPokemonTest`・`TurnAndConservationTest.test_switch_trainer_on_own_side_is_unchanged`・既存の test_trainers.py `SwitchTest` |
| 相手の「とうめい」ははたらかない（コインを投げない）。使っても番は続き、そのあとのワザは出た相手の対戦ポケモンに当たる | p.159（T29）・p.310（再利用） | `SwitchedPokemonTest.test_transparency_is_not_evaluated`・`TurnAndConservationTest` |
| 決定を待つ間は使用中（`trainer_in_use`）。相手の答え・不正な選択（自分の場・相手の対戦ポケモン・場にいない・0 個・2 個）は拒否し、決定は待ったまま。宣言の拒否で状態が変わらない。カードの保存則・渡した状態を変えない・複製と pickle のあとも同じ | p.310（再利用） | `ChoiceTest`・`UsableTest`・`TurnAndConservationTest` |
| 正式な対戦開始から（v0.20 の固定のデッキのディフェンダー 3 枚を突風 3 枚に置き換えた一時的なデッキ。席を入れかえて 6 局ずつ）: 引いて使い、相手の場を入れ替え、その番のワザで出たポケモンにダメージ。不変条件・ログの監査・書き出しの監査 | — | `NaturalGamesTest` |
| 照合の記録（p.255）・写しの組 `pool_v0_21`・研究の対応表（kyuura に記録がない照合の記録・停止コードとして挙げる） | p.255 | `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 組み合わせの対戦（tools/preset_deck_games.py の `--variant gust`） | 一時的なデッキで 40 局・200 局（[v0.21-verification.md](v0.21-verification.md) 5 章）。手順に加えたのは突風の使い方だけ。既定の `--variant preset` の結果は v0.20 と 1 局ごとに同じ |

### 未実装

- 「バトル場をはなれられない」状態（p.325。その状態を持つカードがない。加えるときに突風の扱いを確かめる。GW16）。
- パソコン通信・エネルギー回収・ポケモン育て屋さん（パソコン通信は v0.22、エネルギー回収は v0.23、ポケモン育て屋さんは v0.25 で対応）。

### 原典未確認・未解決

- 新しい未解決の裁定: 相手に控えがいないときの突風（GW5。`UNRESOLVED_GUST_WITHOUT_OPPONENT_BENCH`）。未解決の裁定は 25 件・停止コードは 19 件（v0.20 までの 24 件・18 件は変えていない）。ポケモンいれかえの `UNRESOLVED_SWITCH_WITHOUT_BENCH` は別の問いとしてそのまま。
- 図版が第1弾の版ではない可能性が高い（番号㉘。どの商品の版かは確かめていない。処理は最新の説明にしたがうので変わらない）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、突風の照合の記録（CC-）・最新の説明・p.255 のページの記録・GW5 の論点がない。kyuura の docs/cards/reprints.md が文面の変更を「書き方だけ」と分類しているが、なくなった一文（相手に控えがいない場合は使えない）の扱いの根拠が書かれていない（[gust-v0.21.md](gust-v0.21.md) 7 章）。

## v0.22 で加えたもの（パソコン通信）

v0.22 は、トレーナーのパソコン通信（PMCG1-090）を、照合済みの記録の再利用の手順で加えた版です（版 0.22.0）。使うための条件として手札から 2 枚を選んでトラッシュし、山札から 1 枚を選び出して手札に加え、その山札を切ります。

- [パソコン通信（規定と根拠・再利用した記録・kyuura への報告事項）](computer-search-v0.22.md)
- [v0.22 の検証](v0.22-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 使うための条件: このカードを除く手札が 2 枚以上（合計 1・2 枚なら `INSUFFICIENT_CARDS_IN_HAND`。手札から出す前に拒否し、カードは手札に残る）。ほかの条件はない | p.260 の最新の説明・p.310 の例・p.310 の手順（CS2〜CS5） | test_computer_search_v0_22.py `UsableTest` |
| 段階 1: 使ったプレイヤーが手札からちょうど 2 枚を選び（同じ名前の別のカード可・同じカード 2 回・使用中のこのカード・ほかの領域・相手のカードは不可）、手札の並びの順にトラッシュする（`zones.discard_from_hand`。ログ `discard_from_hand`。公開） | p.260・p.312（CS7〜CS10） | `DiscardStageTest` |
| 段階 2: 使ったプレイヤーが山札からどの種類のカードでも 1 枚を選び（一番上以外も・省略不可・山札 1 枚でも決定を出す）、手札に加え（`zones.search_deck_to_hand`。ログ `search_deck` の `card` は非公開）、その山札を切る（`zones.shuffle_deck`。乱数 `state.rng`） | p.260・p.312（CS11〜CS17） | `SearchStageTest` |
| 不正な答えは拒否し、決定を待ったまま（段階 2 で拒否しても段階 1 のトラッシュは取り消さない）。拒否で状態・乱数が変わらない。カードの保存則（使用中のカードを含む）・渡した状態を変えない・同じ seed と操作で同じ結果・複製と pickle のあとも同じ | p.310（CS21） | `DiscardStageTest`・`SearchStageTest` |
| 解決後: このカードをトラッシュし、番は続く（選んだ進化カードでその番に進化できる）。同じ番に 2 枚目を使える。「カードを引く」ではないので山札 0 枚になっても負けではなく、負けは次の番の最初に引けないとき | p.310・p.312・p.309（CS18〜CS20） | `AfterResolutionTest` |
| 正式な対戦開始から（v0.20 の固定のデッキのディフェンダー 3 枚をパソコン通信 3 枚に置き換えた一時的なデッキ。席を入れかえて 6 局ずつ）: 引いて使い、2 枚トラッシュし、山札から選んだカードをその番の進化・ベンチ・エネルギーに使った。不変条件・ログの監査・書き出しの監査 | — | `NaturalGamesTest` |
| 照合の記録（p.260）・写しの組 `pool_v0_22`・研究の対応表（kyuura に記録がない照合の記録・停止コードとして挙げる） | p.260 | `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 組み合わせの対戦（tools/preset_deck_games.py の `--variant computer`） | 一時的なデッキで 40 局・200 局（[v0.22-verification.md](v0.22-verification.md) 5 章）。手順に加えたのはパソコン通信の使い方だけ。既定の `--variant preset`・v0.21 の `--variant gust` の結果は v0.21 と 1 局ごとに同じ |
| 共通の部品（`zones.shuffle_deck` に `engine._shuffle_deck` の本体を移した・`zones.discard_hand` と `discard_from_hand` のカードを動かす部分を共通にした） | 固定した v0.21（`36e3630`）と別の木・別のプロセスで比べ、290 対戦・48,092 歩で食い違い 0 |

### 未実装

- 見る人ごとに伏せたログ・表示の API（`search_deck` の `card` などの非公開の項目を伏せる変換。architecture-v0.2b.md 9 章から未実装）。
- 山札から種類を指定して選び出すカード、選んだカードを相手に見せるカード（ダウジングマシーンなど）。エネルギー回収（v0.23 で対応）・ポケモン交換おじさん（v0.24 で対応）・ポケモン育て屋さん（v0.25 で対応）。

### 原典未確認・未解決

- 新しい未解決の裁定: 山札が 0 枚のときのパソコン通信（CS6。`UNRESOLVED_COMPUTER_SEARCH_EMPTY_DECK`）。未解決の裁定は 26 件・停止コードは 20 件（v0.21 までの 25 件・19 件は変えていない）。
- 選んだカードを相手に見せる必要はない（CS14）は SUPPORTED（最新の説明に見せる指示がない・p.312 の「引いた」カードの規定・同じページのダウジングマシーンとの比較）。処理には影響しない（ログの項目の公開・非公開だけ）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、パソコン通信の照合の記録（CC-）・最新の説明・p.260 のページの記録・CS6 の論点、p.310 の「使うための条件」の例と p.312 の山札の規定（中を見る・切る）の記録がない（[computer-search-v0.22.md](computer-search-v0.22.md) 7 章）。

## v0.23 で加えたもの（突風とパソコン通信の併用・エネルギー回収）

v0.23 は、突風とパソコン通信を同じデッキに入れた対戦を確かめ、トレーナーのエネルギー回収（PMCG1-076）を照合済みの記録の再利用の手順で加えた版です（版 0.23.0）。エネルギー回収は、使うための条件として手札から 1 枚を選んでトラッシュし、自分のトラッシュの基本エネルギーカード（そのトラッシュしたカードを除く）を最大 2 枚選び出して手札に加えます。

- [エネルギー回収（規定と根拠・再利用した記録・kyuura への報告事項・組み合わせの対戦の変種）](energy-retrieval-v0.23.md)
- [v0.23 の検証](v0.23-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 使うための条件: このカードを除く手札が 1 枚以上（合計 1 枚なら `INSUFFICIENT_CARDS_IN_HAND`。手札から出す前に拒否し、カードは手札に残る）。トラッシュするカードの種類に制限はない | p.257 の最新の説明・p.310 の手順（ER2・ER3） | test_energy_retrieval_v0_23.py `UsableTest` |
| 段階 1: 使ったプレイヤーが手札からちょうど 1 枚を選んでトラッシュする（パソコン通信と同じ `zones.discard_from_hand`・ログ `discard_from_hand`。使用中のこのカード・ほかの領域・相手のカード・0 枚・2 枚は不可） | p.257（ER4・ER5） | `DiscardStageTest` |
| 段階 2: 使ったプレイヤーが、自分のトラッシュの基本エネルギーカードから、段階 1 でトラッシュしたカードを除いて 1〜min(2, 数) 枚を選び（同じ名前の別のカード・タイプの違うカード可。重複・トレーナー・ポケモン・相手のトラッシュ・手札・山札は不可）、手札に加える（`zones.return_discard_to_hand`。ログ `retrieve_energy` は公開） | p.257（ER6〜ER8・ER11〜ER13） | `RetrieveStageTest` |
| 不正な答えは拒否し、決定を待ったまま（段階 2 で拒否しても段階 1 のトラッシュは取り消さない）。拒否で状態・乱数が変わらない。カードの保存則（使用中のカードを含む）・渡した状態を変えない・複製と pickle のあとも同じ | p.310（ER16） | `DiscardStageTest`・`RetrieveStageTest` |
| 解決後: このカードをトラッシュし、番は続く。手に入れた基本エネルギーカードをその番につけられる。同じ番に 2 枚目を使える（もう 1 枚のエネルギー回収をトラッシュに選べる） | p.310（ER14・ER17） | `AfterResolutionTest` |
| 正式な対戦開始から（`mixed`: ディフェンダー 4 枚 → 突風 2 枚・パソコン通信 2 枚。席を入れかえて 6 局ずつ）: 両方を使い、パソコン通信で山札から突風を選んでその番に使った。決定ごとの持ち主・使用中のカードが混ざらない。不変条件・ログの監査・書き出しの監査 | — | `MixedGamesTest` |
| 正式な対戦開始から（`retrieval`: `mixed` からさらにきずぐすり 2 枚 → エネルギー回収 2 枚）: エネルギー回収を引いて使い、手に入れたエネルギーをその番につけた | — | `RetrievalGamesTest` |
| 照合の記録（p.257）・写しの組 `pool_v0_23`・研究の対応表（kyuura に記録がない照合の記録・停止コードとして挙げる） | p.257 | `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 組み合わせの対戦（tools/preset_deck_games.py の `--variant mixed`・`--variant retrieval`） | 一時的なデッキで 40 局・200 局ずつ（[v0.23-verification.md](v0.23-verification.md) 4 章・5 章）。既定の `--variant preset`・`gust`・`computer` の結果は v0.22 と同じ |
| 共通の処理 | `engine.py`・`resolution/`・`zones.py` は変えていない。固定した v0.22（`5844fcf`）と別の木・別のプロセスで比べ、290 対戦・48,092 歩で食い違い 0 |

### 未実装

- 特殊エネルギーのカード（写しにない）。エネルギー回収の選べるものに入らない規定（ER6）は実装したが、特殊エネルギーのカードで確かめるテストはない。
- 見る人ごとに伏せたログ・表示の API（architecture-v0.2b.md 9 章から未実装）。ポケモン交換おじさん（v0.24 で対応）・ポケモン育て屋さん（v0.25 で対応）・ダウジングマシーン・超エネルギー回収。

### 原典未確認・未解決

- 新しい未解決の裁定: エネルギー回収で選べるものがあるのに 0 枚を選べるか（ER9。`UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE`）、使う前のトラッシュに基本エネルギーカードがないときに使えるか（ER10。`UNRESOLVED_ENERGY_RETRIEVAL_WITHOUT_TARGET`）。未解決の裁定は 28 件・停止コードは 22 件（v0.22 までの 26 件・20 件は変えていない）。
- 手に入れたカードの公開（ER13）は SUPPORTED（トラッシュは公開の情報。最新の説明に見せる指示はない）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、エネルギー回収の照合の記録（CC-）・最新の説明（LD-）・ER9・ER10 の論点がない（最新の説明は rule_history.json の ERR-ENERGY-RETRIEVAL にある）。p.257 の図版は第1弾の印刷ではない版の文面（[energy-retrieval-v0.23.md](energy-retrieval-v0.23.md) 7 章）。

## v0.24 で加えたもの（ポケモン交換おじさん）

v0.24 は、トレーナーのポケモン交換おじさん（PMCG1-093）を照合済みの記録の再利用の手順で加えた版です（版 0.24.0）。使うための条件として手札の「たねポケモン」または「進化カード」を 1 枚選び、相手に見せてから山札にもどし、その後、山札の「たねポケモン」または「進化カード」を 1 枚選び出し、相手に見せてから手札に加え、山札を切ります。

- [ポケモン交換おじさん（規定と根拠・再利用した記録・各段階のカードの所在・kyuura への報告事項・組み合わせの対戦の変種）](pokemon-trader-v0.24.md)
- [v0.24 の検証](v0.24-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 使うための条件: このカードを除く手札にたねポケモン・進化カード（1 進化・2 進化）が 1 枚以上（なければ `NO_POKEMON_CARD_IN_HAND`。手札から出す前に拒否し、カードは手札に残る）。山札の中身は条件にしない（山札にポケモンのカードがない・山札が 0 枚でも使える） | p.259 の最新の説明・解説・p.310 の手順（PT2・PT3） | test_pokemon_trader_v0_24.py `UsableTest` |
| 段階 1: 使ったプレイヤーが手札のたねポケモン・進化カードからちょうど 1 枚を選び、相手に見せてから山札の一番下にもどす（`zones.return_hand_to_deck`。ログ `return_to_deck` は公開。トラッシュしない。使用中のこのカード・エネルギー・トレーナー・ほかの領域・相手のカード・0 枚・2 枚は不可） | p.259（PT4〜PT8） | `ReturnStageTest` |
| 段階 2: 使ったプレイヤーが山札のたねポケモン・進化カード（もどしたカード・同じ名前の別のカードを含む。山札のどの位置でも）からちょうど 1 枚を選び出し、相手に見せてから手札に加え（`zones.reveal_deck_to_hand`。ログ `reveal_from_deck` は公開）、山札を切る（`zones.shuffle_deck`）。山札の中身（選べるもの）はログに書かない | p.259・p.312（PT9〜PT15） | `SearchStageTest` |
| 不正な答えは拒否し、決定を待ったまま（段階 2 で拒否しても段階 1 は取り消さない）。拒否で状態・乱数が変わらない。カードの保存則（使用中のカードを含む）・渡した状態を変えない・同じ seed と操作で同じ結果・複製と pickle のあとも同じ | p.310（PT19） | `ReturnStageTest`・`SearchStageTest` |
| 解決後: このカードをトラッシュし、番は続く。手に入れたたねポケモンをベンチに出せる・進化カードで進化できる。進化の制限（その番に場に出たポケモン・最初の番）は変わらない。同じ番に 2 枚目を使える | p.310（PT16・PT17） | `AfterResolutionTest` |
| 正式な対戦開始から（`trader`: `retrieval` からさらにきずぐすり 2 枚 → ポケモン交換おじさん 2 枚。席を入れかえて 6 局ずつ）: 余った進化カードをもどし、手に入れたカードをその番にベンチに出した・進化した・もどしたカードを選び直した。不変条件・ログの監査・書き出しの監査・決定ごとの持ち主 | — | `TraderGamesTest` |
| 照合の記録（p.259）・写しの組 `pool_v0_24`・研究の対応表（kyuura に記録がない照合の記録として挙げる） | p.259 | `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 組み合わせの対戦（tools/preset_deck_games.py の `--variant trader`） | 一時的なデッキで 40 局・200 局（[v0.24-verification.md](v0.24-verification.md) 4 章）。既定の `--variant preset`・`gust`・`computer`・`mixed`・`retrieval` の結果は v0.23 と同じ |
| 共通の処理 | `engine.py`・`resolution/` は変えていない。`zones.search_deck_to_hand`（パソコン通信）のカードを動かす部分を `_deck_to_hand` にまとめた（動き・ログは同じ）。固定した v0.23（`cd641e6`）と別の木・別のプロセスで比べ、290 対戦・48,092 歩で食い違い 0 |

### 未実装

- ベイビィのカード（写しにない）。ポケモン交換おじさんで選べるか（「たねポケモン」か）は確かめていない。
- 見る人ごとに伏せたログ・表示の API（architecture-v0.2b.md 9 章から未実装）。ポケモン育て屋さん（v0.25 で対応）・ダウジングマシーン・超エネルギー回収。

### 原典未確認・未解決

- 新しい未解決の裁定はない。未解決の裁定は 28 件・停止コードは 22 件（v0.23 と同じ）。
- もどす位置（山札の一番下。PT7）は実装上の仮定（そのあと山札を切るので、ルールの結果は変わらない）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、ポケモン交換おじさんの照合の記録（CC-）・最新の説明（LD-）・P43 の p.259 のページの記録・解説の「山札の中にポケモンのカードがなかったら、交換のために入れたポケモンカードを持ってくる」の記録がない（[pokemon-trader-v0.24.md](pokemon-trader-v0.24.md) 8 章）。

## v0.25 で加えたもの（ポケモン育て屋さん）

v0.25 は、トレーナーのポケモン育て屋さん（PMCG1-094）を照合済みの記録の再利用の手順で加えた版です（版 0.25.0）。自分の場のたねポケモンの上に、手札の系統の合う 2 進化カードを直接重ね、1 進化を飛ばして 2 進化ポケモンに進化させます。進化の手順は通常の進化と共通の関数（`evolution.place_evolution_card`）にし、進化の重なりの不変条件をたねポケモン + 2 進化の 2 枚も扱えるようにしました。

- [ポケモン育て屋さん（規定と根拠・再利用した記録・系統の照合方法・重なりの扱い・kyuura への報告事項・組み合わせの対戦の変種）](pokemon-breeder-v0.25.md)
- [v0.25 の検証](v0.25-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 使うための条件: 自分の場の、その番の最初から場に出ていたたねポケモンと、手札の系統の合う 2 進化カードの組があるときだけ（なければ `NO_EVOLUTION_TARGET`。おたがいの最初の番は `FIRST_TURN_EVOLUTION`。手札から出す前に拒否し、カードは手札に残る） | p.259 の最新の説明・解説・p.310（BR2・BR9） | test_pokemon_breeder_v0_25.py `UsableTest` |
| 対象: バトル場・ベンチのたねポケモン（1 進化ポケモン・その番に場に出したたねポケモンは不可）。重ねるのは手札の 2 進化カード（1 進化カードは不可・1 進化カードは要らない） | p.259・p.309・p.310・p.316（BR3〜BR5・BR8・BR10） | `UsableTest`・`DecisionTest` |
| 系統: 2 進化カードの「○○○○から進化」の 1 進化カード（同じ写し）の進化元の名前と、たねポケモンの名前の完全一致（フシギダネ → フシギバナ・ワンリキー → カイリキー・サカキのワンリキー → サカキのカイリキーは可、ワンリキー → サカキのカイリキー・サカキのワンリキー → カイリキー・フシギダネ → カイリキーは不可。名前が同じ別のカード（第4弾のゼニガメ）は同じ系統）。写しで確かめられない組は `UNSUPPORTED_EVOLUTION_LINEAGE` | p.259・p.309・p.324・p.88 の解説（BR6・BR7） | `LineageTest`・`UsableTest.test_other_lineages_are_not_pairs`・`test_unknown_lineage_is_unsupported` |
| 決定: 使ったプレイヤーが、進化させるたねポケモン（`select_pokemon`）→ 重ねる 2 進化カード（`select_evolution_card`）の順に選ぶ。不正な答え（選べないポケモン・カード・相手のもの・数の違い・相手の答え）は拒否し、決定を待ったまま。拒否で状態・乱数が変わらない。渡した状態を変えない・複製と pickle のあとも同じ | p.259・p.310（BR16・BR21・BR22） | `DecisionTest` |
| 進化: 重なりはたねポケモン + 2 進化の 2 枚。場のポケモンの番号・ダメージ・エネルギー・ついているトレーナー（効果と有効期限）・場に出た番を受け継ぎ、特殊状態・持続する効果・にげるの失敗の記録は消える。1 進化カードを作らない・動かさない。このカードはトラッシュに置かれ、番は続く。同じ番に 2 枚目を使える | p.310・p.319・p.322・p.323（BR8・BR11〜BR13・BR18） | `EvolutionResultTest`・`AfterEvolutionTest.test_second_breeder_in_the_same_turn` |
| 進化したあと: フシギバナのエナジートランス・ソーラービームを使える。かがくへんかガスがはたらいていればエナジートランスは使えない。その番にもう一度は進化しない。通常の `EvolvePokemon` ではたねポケモンに 2 進化カードを直接重ねられない。きぜつしたら 2 枚とついているカードをトラッシュし、サイドは 1 枚 | p.310・p.313・v0.8（BR14・BR15・BR19・BR20） | `AfterEvolutionTest` |
| 不変条件: たねポケモン + 2 進化の重なりは、系統が合い、その移り変わりの進化のログ `evolve` に `trainer_card`（1 進化を飛ばして進化させるトレーナー）があるときだけ。ログのない重なり（テストの盤面）・`trainer_card` の誤り・系統の違う重なりは違反。書き出しは形式 9 のまま | p.319・p.324（BR13・BR20） | `InvariantTest` |
| 進化したあとの HP がダメージ以下になる組は、使う前・選んだときに `UNRESOLVED_EVOLUTION_HP`（v0.4a の H1。変えていない） | p.310・p.323（BR17） | `UsableTest.test_hp_at_or_below_the_damage_is_unresolved` |
| 正式な対戦開始から（`breeder`: デッキ A は `trader` のまま、デッキ B だけマサキ 2 枚 → ポケモン育て屋さん 2 枚）: フシギダネをフシギバナに進化させ、エナジートランス・ワザを使った。決定ごとの持ち主・使用中のカード・トレーナーのログの並び・不変条件・ログの監査・書き出しの監査 | — | `BreederGamesTest` |
| 照合の記録（p.259）・写しの組 `pool_v0_25`・研究の対応表（kyuura に記録がない照合の記録として挙げる） | p.259 | `RegistrationTest`・test_trainers.py・test_cards.py・test_research_links_v0_18e.py |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 組み合わせの対戦（tools/preset_deck_games.py の `--variant breeder`） | 一時的なデッキで 40 局・200 局（[v0.25-verification.md](v0.25-verification.md) 4 章）。既定の `--variant preset`・`gust`・`computer`・`mixed`・`retrieval`・`trader` の結果は v0.24 と同じ |
| 共通の処理 | `engine._evolve_pokemon` の進化の手順を `evolution.place_evolution_card` に分け（動き・ログは同じ）、進化の重なりの不変条件を一般にした。`resolution/` は変えていない。固定した v0.24（`6ee7c40`）と別の木・別のプロセスで比べ、290 対戦・48,092 歩で食い違い 0 |
| 持続する効果が進化で消えること | 自分の番に自分の持続する効果が残る盤面は自然な対戦では起こらないので、盤面を直接作ったテストだけ |

### 未実装

- 退化・ベイビィ・ほかの 1 進化を飛ばす効果（重なりの前提を見直す必要がある。[pokemon-breeder-v0.25.md](pokemon-breeder-v0.25.md) 10 章）。
- 1 進化カードが写しにない 2 進化カード（リザードンなど。参照カード）は、育て屋さんで系統を確かめられない（`UNSUPPORTED_EVOLUTION_LINEAGE`。カードも未対応）。
- 見る人ごとに伏せたログ・表示の API（architecture-v0.2b.md 9 章から未実装）。ダウジングマシーン・超エネルギー回収。

### 原典未確認・未解決

- 新しい未解決の裁定はない。進化したあとの HP がダメージ以下になる組は v0.4a の H1 と同じ問い・同じコード。未解決の裁定は 28 件・停止コードは 22 件（v0.24 と同じ）。
- 決定の順番（ポケモン → カード）は実装上の判断（p.310 の進化の手順 1 の順。結果は変わらない）。

### 見つけた事項（kyuura への報告事項）

- kyuura に、ポケモン育て屋さんの照合の記録（CC-）・最新の説明（LD-）・P43 の p.259 のページの記録、解説の「対戦開始2回めの自分の番で」「1進化ポケモンカードをかなり減らして」の記録、1 進化を飛ばす進化と系統の決め方の記録がない（[pokemon-breeder-v0.25.md](pokemon-breeder-v0.25.md) 9 章）。

## v0.26 で加えたもの（固定のデッキの第2版）

v0.26 は、固定のデッキの第2版（`hitmonchan-dewgong-v2`・`venusaur-parasect-v2`）を、第1版と別の識別子で加えた版です（版 0.26.0）。デッキの定義と、利用・検証の道具の作業で、新しいカードの効果・裁定は加えていません。

- [固定のデッキの第2版（全構成・変更の理由・進め方・育て屋さんと通常の進化の使い分け・比較の結果・自動操作の限界）](preset-decks-v0.26.md)
- [v0.26 の検証](v0.26-verification.md)

### 実装済み・テスト済み

| 項目 | 根拠 | テスト |
|---|---|---|
| 第2版の 2 つのデッキ（`kyuura_engine.decks` の `PRESET_DECKS` に加えた。v0.20 の `PresetDeck` の仕組みのまま）。60 枚・同じ名前 4 枚まで・たねポケモン・すべてのカードとワザ・特殊能力が対応済み・進化の関係・照合の記録 | p.308（構築）・p.309・p.310（進化）。既存の記録を再利用 | test_preset_decks_v0_20.py `DeckConstructionTest`（登録のすべて）・test_preset_decks_v0_26.py `SecondVersionTest` |
| 第1版の識別子と中身は変えていない（v0.20 の文書の表と同じ）。開始の例・対戦の道具の既定は第1版のまま | — | `FirstVersionKeptTest` |
| 読み出した一覧を変えても、ほかの取得（同じデッキ・別の版）に影響しない | — | `SecondVersionTest.test_reading_one_deck_does_not_change_another` |
| 正式な開始（`new_game`）から第2版で対戦できる（第2版どうしの 2 局で、パソコン通信・エネルギー回収・突風を使い、フシギバナにフシギソウ経由とポケモン育て屋さん経由の両方で進化。不変条件・ログの監査・書き出しの監査・トレーナーのログの並び） | — | `SecondVersionGamesTest` |
| 開始の例（`--deck0`・`--deck1`・`--list`）と対戦の道具（`--deck-a`・`--deck-b`）で選べる。知らない識別子・第2版に使えない変種・0 局は、1 局も始めずに拒否する | — | `SelectionTest` |
| 比べる道具（tools/preset_deck_comparison.py）: 4 組を同じ seed・席の入れかえ・同じ手順で対戦させ、終わり方・監査・指標を数える。攻撃できなかった理由は、やり直した状態でエンジンにワザを渡して確かめる | — | `ComparisonToolTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 4 組の比較（80 局・補足の 320 局） | 結果と分母は [preset-decks-v0.26.md](preset-decks-v0.26.md) 6・7 章。終わり方は通常の勝敗と既知の停止（`UNRESOLVED_MULLIGAN_COMPENSATION`）だけで、`UNRESOLVED_…` の拒否・手数の上限・想定外の拒否・内部エラー・監査の失敗は 0 |
| 既存の変種（`preset`〜`breeder`）の結果 | v0.25（`548dd65`）の木と今の木で、7 つの変種の 40 局ずつの結果が同じ（[v0.26-verification.md](v0.26-verification.md)） |

### 未実装

- 対戦相手の AI・合法な操作の一覧・人間が最後まで遊べる操作画面・状態の保存と復元（今回の範囲外）。
- 決まった手順の偏り（コラッタを交代役に使えていない・突風の選び方・育て屋さんと組み合わせるフシギバナを探さない）は直していない（[preset-decks-v0.26.md](preset-decks-v0.26.md) 9 章）。

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはない（未解決の裁定 28 件・停止コード 22 件のまま）。対戦で止まったのは既存の `UNRESOLVED_MULLIGAN_COMPENSATION`（対戦準備）だけ。

### 見つけた事項

- デッキ B2 は第1版より引き直し・ベンチが空のまま負けた局・使わずに終わった進化カードが少なく、エネルギー不足で攻撃できなかった番は少し多い。デッキ A2 は初期案でエネルギー不足の番が増えたので、1 回だけ調整した（[preset-decks-v0.26.md](preset-decks-v0.26.md) 4・8 章）。kyuura への新しい報告事項はない。

## v0.27 で加えたもの（ストライク）

v0.27 は、ストライク（PMCG2-017。ポケモンジャングル）を加えた版です（版 0.27.0）。

- 「つるぎのまい」は、ワザを使ったストライク自身に持続する効果（`NextTurnAttackDamage`）を与えます。
- 次の自分の番の「きりさく」のダメージを、p.321 の 2 段階で「60」にします。

- [ストライク（規定 SC1〜SC22・根拠・実装・対戦・A2 への採用について分かったこと）](scyther-v0.27.md)
- [v0.27 の検証](v0.27-verification.md)

### 実装済み・テスト済み

テストのファイルは tests/test_scyther_v0_27.py（以下「単体」）と tests/test_scyther_games_v0_27.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| カードの情報・登録 | p.56 | 単体 `RegistrationTest` |
| ・最新の説明にしたがう（印刷の文面の「2倍」にしたがわない） | | |
| ・ダメージが変わるワザを位置と名前で登録し、同じカードのほかのワザと照合する（合わなければ未対応） | | |
| ・パラセクトの同じ名前の「きりさく」は変えない | | |
| 「つるぎのまい」は自分に効果を与え、番は終わる。<br>効果ははたらく番（与えた番 + 2）だけにはたらき、あいだの相手の番は何もしない。<br>はたらく番の終わりに消え、ワザを使わなくても消える | p.57・p.56・p.321 | 単体 `SwordsDanceTest` |
| はたらく番にもう一度「つるぎのまい」を使うと、新しい効果を与え、前の効果は期限で消える（重ねて大きくならない） | p.57・p.323（SUPPORTED） | 単体 `test_swords_dance_again_on_the_boosted_turn`、対戦 `test_swords_dance_again_on_the_active_turn` |
| ほかのストライク・ほかのワザに移らない。<br>にげる・ポケモンいれかえ・相手の突風・ふきとばし・きぜつで消える | p.57・p.311・p.322 | 単体 `SwordsDanceTest`、対戦 `test_opponent_gust_removes_the_effect` |
| ねむり・マヒ: 宣言できない（効果は期限で消える）。どくは関係しない。<br>こんらん: 「うら」なら「つるぎのまい」は効果を与えず、「きりさく」は自分に 20（効果は関係しない）。<br>エネルギー不足: 宣言できない。<br>拒否で状態・乱数・ログは変わらない。呼び出し側の状態を変えない | p.309・p.311・p.322 | 単体 `ConditionTest` |
| ダメージ計算 | p.321 | 単体 `DamageOrderTest`、対戦 `test_pluspower_after_step_2` |
| ・2 段階でその数にし、そのあとに弱点・抵抗力・プラスパワー・ディフェンダー | | |
| ・「ダメージを受けない」相手は計算しない | | |
| ・同じ段階に加算でない効果が重なれば止める | | |
| 宣言の前の確かめ（C18）と `preview_attack_damage` が 60 で計算する（本処理と同じ関数）。<br>どの先読みの方法でも同じ答え | p.321・v0.10 の C18 | 単体 `PreflightTest`・`DamageOrderTest.test_preview_matches_the_damage` |
| 書き出し・不変条件 | — | 単体 `StateAndFormatTest` |
| ・書き出しの形式 8・9 は効果を書き、形式 1〜7 は `ValueError` | | |
| ・不変条件: はたらく番・バトル場だけ・登録の値・同じはたらく番の重複 | | |
| 正式な開始（`new_game`）から（構成 B）: 「つるぎのまい」→ 次の自分の番の「きりさく」60、プラスパワー 70、相手の突風で消える | p.56・p.57・p.321 | 対戦 `ConfigBGamesTest` |
| 構成 A: 「つるぎのまい」は使えず、「きりさく」は 30 から計算 | — | 対戦 `ConfigAGamesTest` |
| どの局も、やり直したログが同じで、監査（不変条件・ログ・書き出し・トレーナーのログの並び）が通る | — | 対戦 `ConfigAGamesTest`・`ConfigBGamesTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| 進化で効果が消える（p.310・p.323） | ストライクの進化カードは範囲外で写しにないので起こらない。持続する効果の一般の処理（v0.4b）のまま |
| 2 段階の効果どうしの順番（ワザを使うプレイヤーが決める。p.321） | 決定は未実装で、加算でない効果が重なったら `RuntimeError`。今の対応カードでは起こらない（計算の単体テストだけ） |

### 未実装

- 進化先・ほかの「次の自分の番」の効果（「きあいだめ」「ウォーターパワー」）・2 段階のほかの「ダメージを変更する効果」。
- 対戦の手順にストライクのための手順はない。
  - 交代役として「にげる」を使う判断はない（特殊状態を直すとき・特殊状態を与えるポケモンへ入れ替えるときだけ）。
  - 「つるぎのまい」の効果に合わせたエネルギーのつけ先の判断もない。

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはありません（未解決の裁定 28 件・停止コード 22 件のまま）。
- 既存の裁定の分類は変えていません。

### 見つけた事項

- kyuura の「つるぎのまい」の文面は印刷の文面（「2倍」）で、最新の説明（「「60」になる」）の LD- がありません。
- このカードの CC-・p.57 のワザ解説の記録もありません（報告事項。[data-provenance.md](data-provenance.md)）。
- 構成 A（A2 のコラッタ 2 枚 → ストライク 2 枚）は「つるぎのまい」を使えず、ワザを使わずに終えた番が元の A2 より多くなりました（20 局ずつ、118 → 152）。
  - 交代役としての価値は、手順で評価できません。A2 への採用は決めていません（[scyther-v0.27.md](scyther-v0.27.md) 7 章）。

## v0.28 で加えたもの（既存の効果の型で加えたポケモン 10 枚）

v0.28 は、既存の効果の型の登録だけで対応できるポケモン 10 枚を、まとめて加えた版です（版 0.28.0）。
新しい型・要素・状態・決定・公開 API・ログのイベントの種類・書き出しの形式はなく、`engine.py`・`resolution/` は変えていません。

- [既存の効果の型で加えたポケモン 10 枚（カードの一覧・効果との対応・根拠・資料の再利用と追加の確認・検証の範囲・報告事項）](existing-effect-pokemon-v0.28.md)

| id | カード | ワザと型 |
|---|---|---|
| PMCG3-022 | ラプラス（化石の秘密） | みずでっぽう `ExtraEnergyDamage(水, 10, 2)`・あやしいひかり `ConfuseOnHeads` |
| PMCG1-026 | スターミー（ヒトデマンから進化） | じこさいせい `DiscardEnergyAndRemoveAllCounters(水)`・スターフリーズ `ParalyzeOnHeads` |
| PMCG2-021 | トサキント | つのでつく `DamageOnly` |
| PMCG2-022 | アズマオウ（トサキントから進化） | つのでつく・たきのぼり `DamageOnly` |
| PMCG2-018 | カイロス | まんりきばさみ `ParalyzeOnHeads`・ハサミギロチン `DamageOnly` |
| PMCG2-006 | タマタマ | さいみんじゅつ `PutToSleep`・やどりぎのタネ `DamageAndRemoveCounters(1)` |
| PMCG2-035 | プリン | こもりうた `PutToSleep`・はたく `DamageOnly` |
| PMCG1-068 | ラッキー | まるまる `PreventDamageOnHeads`・すてみタックル `DamageAndSelfDamage(80)` |
| PMCG1-045 | スリープ | はたく `DamageOnly`・あやしいひかり `ConfuseOnHeads` |
| PMCG3-012 | シェルダー（化石の秘密） | ちょうおんぱ `ConfuseOnHeadsWithoutDamage`・からをとじる `PreventDamageOnHeads` |

### 実装済み・テスト済み

テストのファイルは tests/test_existing_effect_pokemon_v0_28.py（以下「単体」）と tests/test_existing_effect_games_v0_28.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 19 のワザの位置・名前・型・パラメーター・出典・照合の文面。ほかの位置の登録はない | 各カードのページ | 単体 `RegistrationTest`、tests/test_effects.py |
| 型の検査が取りちがえ（ダメージのある・ないこんらん・ねむり、エネルギーの種類など）を拒否する | p.320 | 単体 `test_checks_reject_wrong_types_and_parameters` |
| ダメージのある特殊状態のワザはダメージ → ワザのコイン → 特殊状態、ダメージのないワザはダメージのログがない。ねむりのワザはコインがない | p.320・各カードのページ | 単体 `StatusAttackTest` |
| ラプラスのみずでっぽう: 多い「水」1 個につき 10、2 個ぶんまで。ほかのエネルギーは数えない | p.116・p.90 | 単体 `LaprasTest` |
| スターミーのじこさいせい: 選べるのは「水」の基本エネルギーカードだけ。すべてとりのぞく | p.112・p.151 | 単体 `StarmieTest` |
| ラッキーのすてみタックル: 自分に 80。宣言の前の確かめ（C18）が自分への 80 を数える（3 つの先読みの方法で同じ） | p.235・p.321 | 単体 `ChanseyTest` |
| スターミー・アズマオウの進化（名前・最初の番・その番に出したたねポケモン） | p.310 | 単体 `EvolutionTest` |
| 既知の未解決の境界（T19b・G37）は既存のコードで止まる | v0.9・v0.11 | 単体 `KnownUnresolvedTest` |
| 正式な開始（`new_game`）から: 10 枚が場に出て、スターミー・アズマオウに進化し、19 のワザがどれも宣言される。どの局も通常の勝敗で終わり、監査が通る | — | 対戦 `NewCardGamesTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| スターミーのじこさいせいの「トラッシュできないとき」 | 必要なエネルギー（水水）を基本エネルギーでしか払えないので起こらない（v0.7 の K3 と同じ。特殊エネルギーを加えるときに見直す） |
| ラッキーのまるまるの効果で、トレーナーカードによるダメージも受けない（p.235 の解説） | ダメージを与えるトレーナーが対応カードにないので起こらない |

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはありません（未解決の裁定 28 件・停止コード 22 件のまま）。既存の裁定の分類は変えていません。
- 検証用デッキの 60 局（3 組 × 2 席 × seed 0〜9）: 通常の勝敗 59・既知の停止 1（`UNRESOLVED_MULLIGAN_COMPENSATION`）・`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS` で拒否されたあと続けた 4 回・
  手数の上限・想定外の拒否・内部エラー・監査の失敗 0（[existing-effect-pokemon-v0.28.md](existing-effect-pokemon-v0.28.md) 5 章）。

### 全体テスト

- 1 回目（Python 3.13.16）: 2,162 件のうち 2 件が失敗、1 件スキップ。失敗は、登録を数え上げる 2 つのテスト（tests/test_transparency_v0_9.py の T19b のワザの名前の一覧、
  tests/test_unresolved_rulings_v0_3d.py のこんらんの 20 が 40 になるポケモンの一覧）の期待値が古かったため。期待値を直した（[existing-effect-pokemon-v0.28.md](existing-effect-pokemon-v0.28.md) 4 章）。
- 2 回目（最終のコード。コミット `c76581a` と同じコード）: Python 3.13.16 で 2,162 件、成功、スキップ 1 件（tests.test_cross_version_compatibility の `FullComparisonTest.test_no_differences`。C 段階の大きな比較で、`KYUURA_COMPAT_BASE` を設定したときだけ走る）。6 分 54 秒。

### 見つけた事項

- 10 枚とも kyuura に照合の記録（CC-）・最新の説明（LD-）がありません。印刷の文面と最新の説明を区別した記録もありません（報告事項。[data-provenance.md](data-provenance.md)）。
- タマタマの 2 つめのワザ名は誌面ではひらがなの「やどりぎのたね」、kyuura は「やどりぎのタネ」。ラプラスのみずでっぽうの印刷の文面は、図版では「エネルギーカード」と読めます。

## v0.29 で加えたもの（既存の効果の型で加えたポケモン 14 枚）

v0.29 は、既存の効果の型の登録だけで対応できるポケモン 14 枚を、まとめて加えた版です（版 0.29.0）。2026-10-15 からのカードデータの方針（[card-data-policy.md](card-data-policy.md)）で加えた最初のカードで、
kyuura の `data/cards.json`（`ecb2d69`）を採用し、pcg-search.com の同じ版のページと照合しました（ガイドブックは読んでいない）。
新しい型・要素・状態・決定・公開 API・ログのイベントの種類・書き出しの形式はなく、`engine.py`・`resolution/` は変えていません。保留・分離したカードはありません。

- [既存の効果の型で加えたポケモン 14 枚（カードの一覧・効果との対応・判断・採用と外部照合の記録・検証の範囲）](existing-effect-pokemon-v0.29.md)

| id | カード | ワザと型 |
|---|---|---|
| PMCG1-024 | ニョロモ | みずでっぽう `ExtraEnergyDamage(水, 10, 2)` |
| PMCG4-001 | アーボ（ロケット団） | かみつく `DamageOnly`・どくばり `PoisonOnHeads` |
| PMCG4-002 | ズバット（ロケット団） | ぶつかる・かみつく `DamageOnly` |
| PMCG4-003 | ナゾノクサ（ロケット団） | ねむりごな `PutToSleep`・どくのこな `PoisonWithoutDamage` |
| PMCG4-005 | ドガース（ロケット団） | たいあたり `DamageOnly`・どくガス `PoisonOnHeads` |
| PMCG4-027 | ビリリダマ（ロケット団） | スピードボール `DamageOnly` |
| PMCG4-040 | ワンリキー（ロケット団） | パンチ・キック `DamageOnly` |
| PMCG4-051 | ミニリュウ（ロケット団） | まきつく `ParalyzeOnHeads` |
| PMCG5-001 | タケシのズバット | つばさでうつ `DamageOnly`・どくのきば `PoisonOnHeads` |
| PMCG5-026 | カスミのトサキント | みだれづき `CoinFlipDamage(2, 10)`・ちょうおんぱ `ConfuseOnHeadsWithoutDamage` |
| PMCG5-037 | マチスのコイル（HP 40 の版） | でんきショック `ParalyzeOnHeads`・たいあたり `DamageOnly` |
| PMCG5-038 | マチスのビリリダマ | スピンボール `CoinFlipDamage(1, 20)`・ダブルスピン `CoinFlipDamage(2, 20)` |
| PMCG5-046 | タケシのイシツブテ（HP 50 の版） | いしなげ `CoinFlipDamage(3, 10)` |
| PMCG5-061 | タケシのベロリンガ | ベロではたく `DamageOnly`・たたきつける `CoinFlipDamage(2, 30)` |

### 実装済み・テスト済み

テストのファイルは tests/test_existing_effect_pokemon_v0_29.py（以下「単体」）と tests/test_existing_effect_games_v0_29.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 24 のワザの位置・名前・型・パラメーター・出典（`kyuura data/cards.json`）。処理に使う文面は印刷の文面。ほかの位置の登録・特殊能力はない | 採用の記録（`card_sources.json`） | 単体 `RegistrationTest`、tests/test_effects.py、tests/test_card_sources.py、scripts/check_card_sources.py |
| コインの枚数・1 枚あたりのダメージが写しの目安と説明文の枚数のとおり。「おもて」の数 0〜枚数のすべてで基本となるダメージが合う | 写しの文面 | 単体 `test_parameters_follow_the_card_data`・`CoinDamageTest` |
| ダメージのある特殊状態のワザはダメージ → ワザのコイン → 特殊状態、ダメージのないワザはダメージのログがない。ねむりごな・どくのこなはコインがない | 写しの文面・p.320（既存の型の規定） | 単体 `StatusAttackTest`・`test_programs_keep_damage_and_no_damage_statuses_apart` |
| ニョロモのみずでっぽう: 多い「水」1 個につき 10、2 個ぶんまで。ほかのエネルギーは数えない | 写しの文面・LD-PMCG1-032-ATK0（カメックスの記録） | 単体 `PoliwagTest` |
| 同じ名前の別のカード（第1弾のワンリキー・ビリリダマ・ミニリュウ、リーダーズスタジアムの別の版のマチスのコイル・タケシのイシツブテ）と取り違えていない | 写し・pcg-search.com の版 | 単体 `test_same_name_cards_are_different_ids`・`test_adoption_records` |
| 既知の未解決の境界（`UNRESOLVED_PREVENTED_COIN_DAMAGE`・T19b）は既存のコードで止まる | v0.4b・v0.9 | 単体 `CoinDamageTest`・`KnownUnresolvedTest` |
| 正式な開始（`new_game`）から: 14 枚が場に出て、24 のワザがどれも宣言される。どの局も通常の勝敗で終わり、監査が通る | — | 対戦 `NewCardGamesTest` |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| みずでっぽうの上限（「水」4 個以上で 30）・「ダメージを受けない」相手へのコインのダメージ・T19b・ロケット団のワンリキー → 第1弾のゴーリキー | 検証用デッキの対戦では起こらない（単体テストだけで確かめた。[existing-effect-pokemon-v0.29.md](existing-effect-pokemon-v0.29.md) 4.3） |

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはありません（未解決の裁定 28 件・停止コード 22 件のまま）。既存の裁定の分類は変えていません。
- 14 枚は、方針により『オフィシャルブック2000』とは照合していません（最新の説明・エラッタ・裁定の記録が kyuura にないので、処理に使う文面は kyuura の印刷の文面）。
- 検証用デッキの 60 局（3 組 × 2 席 × seed 0〜9）: 通常の勝敗 60・`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS` で拒否されたあと続けた 1 回・
  停止・手数の上限・想定外の拒否・内部エラー・監査の失敗 0（[existing-effect-pokemon-v0.29.md](existing-effect-pokemon-v0.29.md) 4.2）。

### 全体テスト

- [existing-effect-pokemon-v0.29.md](existing-effect-pokemon-v0.29.md) 4.4 の「結果」。

### 見つけた事項

- pcg-search.com との照合で違いは見つかりませんでした（14 件とも `match`）。kyuura への報告事項はありません。

## v0.30 で加えたもの（エネルギーをトラッシュしてダメージを与えるワザの共通化とポケモン 5 枚）

v0.30 は、「自分の炎エネルギーカードを 1 枚トラッシュして、相手にダメージを与える」ワザを 1 つの型 `DiscardEnergyThenDamage` にまとめ、ポケモン 5 枚（ワザ 9。新しく登録したのは 8）を
加えた版です（版 0.30.0。対応ポケモン 72 → 77）。処理は kyuura の `RUL-ENERGY-DISCARD-ATTACKS`（確実）にしたがいます（トラッシュはワザの効果で、宣言 → こんらんの確認 → ワザの内容の処理でトラッシュ）。
カードデータは kyuura の `data/cards.json`（`ecb2d69`）を採用し、pcg-search.com の同じ版のページと照合しました（ガイドブックは読んでいない）。v0.7 のじこさいせいの要素をトラッシュととりのぞく処理に分け、
トラッシュの要素（`DiscardOwnEnergy`）を共通にしました。決定の種類・ログのイベントの種類・状態の型・書き出しの形式・公開 API は変えていません。`engine.py` は変えていません。

- [エネルギーをトラッシュしてダメージを与えるワザの共通化と、ポケモン 5 枚の追加（仕様・カードごとの整理・保留したカード・記録・検証）](discard-energy-attacks-v0.30.md)

| id | カード | ワザと型 |
|---|---|---|
| PMCG1-014 | ヒトカゲ | ひっかく `DamageOnly`（v0.2a から）・ひのこ `DiscardEnergyThenDamage(炎)` |
| PMCG1-017 | リザード（ヒトカゲから進化） | きりさく `DamageOnly`・かえんほうしゃ `DiscardEnergyThenDamage(炎)` |
| PMCG1-019 | ウインディ（ガーディから進化） | かえんほうしゃ `DiscardEnergyThenDamage(炎)`・とっしん `DamageAndSelfDamage(30)` |
| PMCG1-020 | ブーバー | ほのおパンチ `DamageOnly`・かえんほうしゃ `DiscardEnergyThenDamage(炎)` |
| PMCG4-013 | ポニータ（第4弾ロケット団。第1弾のポニータ PMCG1-016 とは別のカード） | ひのこ `DiscardEnergyThenDamage(炎)` |

### 実装済み・テスト済み

テストのファイルは tests/test_discard_energy_attacks_v0_30.py（以下「単体」）と tests/test_discard_energy_games_v0_30.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 9 のワザの位置・名前・型・パラメーター・処理に使う文面と出典（第1弾の 4 つは RUL- の最新の説明、とっしん・第4弾のポニータのひのこは kyuura の印刷の文面） | RUL-ENERGY-DISCARD-ATTACKS・採用の記録（`card_sources.json`）・研究の対応表の `errata_text`・`errata_scope` | 単体 `RegistrationTest`、tests/test_effects.py、tests/test_card_sources.py、scripts/check_card_sources.py・check_research_links.py |
| 宣言ではトラッシュせず、ワザを使ったプレイヤーが選んだ「炎」の基本エネルギーカード 1 枚をトラッシュしてからダメージ。余分に捨てない・保存則・炎 1 枚でも決定 | RUL-（ワザの効果としてトラッシュ）・p.309・K2 | 単体 `DiscardThenDamageTest` |
| 必要なエネルギーが足りない宣言・不正な答えは、状態・乱数・ログを変えずに拒否。`apply_command` は渡された状態を変えない | p.309・v0.2a の約束 | 単体 `DiscardThenDamageTest` |
| 弱点・抵抗力・プラスパワー・ディフェンダー・「ダメージを受けない」状態・「とうめい」・「はんげき」との組み合わせ。相手がダメージを受けなくてもトラッシュはすんでいる。こんらんの「うら」ではトラッシュしない | RUL- の流れ・p.309・p.321 | 単体 `DamageCalculationTest` |
| C18・W24 で宣言の前に止まり、先読みの 3 つの方法の結果が同じ。試す結果の数は上限に届かない | 既存の C18・W24・v0.16c | 単体 `PreflightTest` |
| トラッシュできない場合は起こらず、起こったら `RuntimeError` | K3 と同じ扱い | 単体 `UnreachableTest` |
| ヒトカゲ → リザード・ガーディ → ウインディの通常の進化・名前の合わない進化の拒否 | p.310（名前の完全一致） | 単体 `EvolutionTest` |
| 正式な開始（`new_game`）から: 5 枚が場に出て（リザード・ウインディは進化）、9 のワザがどれも宣言され、トラッシュは宣言ごとに 1 回でダメージの要素の前。監査が通る | — | 対戦 `FireGamesTest` |
| じこさいせい（v0.7）の動きが v0.29 と同じ | 固定した v0.29（`102bc6c`）との 1 歩ごとの比較 | tools/engine_lockstep.py（[discard-energy-attacks-v0.30.md](discard-energy-attacks-v0.30.md) 6.4） |

### 実装済み・テスト限定

| 項目 | 状況 |
|---|---|
| こんらんの「うら」・「ダメージを受けない」状態・「とうめい」・抵抗力で最終ダメージ 0・C18・W24 | 検証用デッキの対戦では起こらない（単体テストだけで確かめた。[discard-energy-attacks-v0.30.md](discard-energy-attacks-v0.30.md) 6.3） |

### 原典未確認・未解決

- 新しい未解決の裁定・停止コードはありません（未解決の裁定 28 件・停止コード 22 件のまま）。既存の裁定の分類は変えていません。
- 炎以外のエネルギーをトラッシュするワザに同じ説明が当てはまるかは、kyuura の記録の未解決の問いです。型の `check` が炎以外の登録を拒否します。
- 「トラッシュできないとき」は今の対応カードでは起こりません。特殊エネルギー・ほかのワザを使うワザを加えるときに処理を加えます（第4弾のポニータの「0になる」と最新の説明の「なくなる」の違いもこの場合だけ）。
- 保留したカード（キュウコン・リザードン・サンダー・わるいリザードなど 22 枚）は、[discard-energy-attacks-v0.30.md](discard-energy-attacks-v0.30.md) 4 章。
- 検証用デッキの 60 局（3 組 × 2 席 × seed 0〜9）: 通常の勝敗 59・対戦準備の既知の未解決（`UNRESOLVED_MULLIGAN_COMPENSATION`）で停止 1・想定外の拒否・内部エラー・手数の上限・監査の失敗 0。

### 全体テスト

- [discard-energy-attacks-v0.30.md](discard-energy-attacks-v0.30.md) 6.5。

### 見つけた事項

- kyuura の `RUL-ENERGY-DISCARD-ATTACKS` の `cards` はウインディだけ（ヒトカゲ・リザード・ブーバー・キュウコンの同じ文面のワザがない）。ヒトカゲの「ひのこ」の LD- はない。pcg-search.com のウインディの見出しは「ウィンディ」。
  どれも kyuura への報告事項です（[data-provenance.md](data-provenance.md) の v0.30 の章）。


## v0.31 で加えたもの（v0.30 で保留した 22 枚の一括実装）

v0.30 で保留した 22 枚と、その進化元 7 枚を、共通の仕組みをまとめて加えて対応にしました（対応ポケモン 77 → 106）。カードごとの整理・仕組み・資料・
原典（記録）で決められない場面・互換性・検証は [held-cards-v0.31.md](held-cards-v0.31.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_held_cards_v0_31.py（以下「カード」）・tests/test_held_cards_v0_31_mechanisms.py（以下「仕組み」）・
tests/test_held_cards_v0_31_stops.py（以下「止める」）・tests/test_held_cards_v0_31_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 22 枚が v0.30 の文書 4 章の一覧と同じ。29 枚のすべてのワザ（52）・特殊能力（3）の登録・写しとの一致・処理に使う文面と出典・採用の記録・外部照合・進化の系統 | kyuura データの採用（card_sources.json）・RUL-ENERGY-DISCARD-ATTACKS・TXT-CHARIZARD・card_differences の PMCG1-067 | カード `CardDataTest` |
| すべてのワザを 1 回以上使い、印刷の文面（または記録の文面）のとおり。先読みの 3 つの方法で結果・乱数が同じ | 同上・p.309・p.321（既存の記録の再利用） | カード `AttackTest` |
| 新しい決定の持ち主・選べるもの・数・不正な答えの拒否と原子性、トラッシュの順番、コインとトラッシュ・ダメージの順番、カードの総数 | p.309（ワザの手順）・v0.2a の約束 | 仕組み `DecisionTest`・`ConservationTest` |
| 持続する効果（みちづれ・バリアー・ちいさくなる・しっぽをふる）のはたらく番・期限・ベンチにもどったとき | p.311・p.321・p.322・p.323（既存の記録の再利用） | 仕組み `PersistentEffectTest` |
| プラスパワー（控えへのダメージは変えない）・ディフェンダー・「弱点・抵抗力に関係なく」・こんらんとトラッシュの時点 | p.257・p.321・RUL-ENERGY-DISCARD-ATTACKS | 仕組み `DamageModifierTest`・`ConfusionTest` |
| エナジーバーン・しぜんになおる・ほのおでかいふく（使えない特殊状態・かがくへんかガス・回数・番の終わり） | TXT-CHARIZARD・kyuura の印刷の文面 | 仕組み `PowerTest` |
| 相手のワザを自分のワザとして使う（選べるワザ・条件の扱い・弱点・決定） | 印刷の文面・card_differences の PMCG1-067 | 仕組み `CopyAttackTest` |
| 書き出しの形式 10 | — | 仕組み `FormatTest` |
| 52 のワザ × 相手 4 × こんらん 2 × コイン 3 の 1,248 盤面で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 仕組み `PreflightParityTest` |
| 停止コード 15 と `UNSUPPORTED_COPIED_ATTACK` の止まる場合と隣の止まらない場合 | 5 章 | 止める |
| 正式な開始から 48 局で、29 枚・52 のワザ・3 つの特殊能力をどれも使い、監査がすべて通る | — | 対戦 |
| 共通の処理の変更で、v0.30 までのカードの動きが変わらない | 固定した v0.30（`43fed61`）との 1 歩ごとの比較 | tools/engine_lockstep.py（[held-cards-v0.31.md](held-cards-v0.31.md) 9.4） |

### 部分対応・制限

| 項目 | 状況 |
|---|---|
| 先読みの上限（4,096 通り） | れんぞくファイヤーボール（炎 8 枚以上）・エナジーボム・ほうでん・やまやき（エネルギーが多いとき）は `UNSUPPORTED_PREFLIGHT_LIMIT` で拒否（[held-cards-v0.31.md](held-cards-v0.31.md) 8 章。エナジーボムは v0.424 で、同じ基本エネルギーカードをまとめて数える。ファイヤーラッシュは v0.446 で、特殊能力のない控えの同じ基本エネルギーカードを枚数だけにまとめる） |
| 相手のワザとして使えないワザ | ほのおのかべ・こうらがえし・つるぎのまいは `UNSUPPORTED_COPIED_ATTACK`（エンジンの未対応。裁定の問いではない） |
| 窓の途中の決定 | 加えていない（v0.18d の DEFER のまま） |

### 原典未確認・未解決

- 新しい未解決の裁定は HC1〜HC10 の 10 件（上の「裁定が未解決」の表と [held-cards-v0.31.md](held-cards-v0.31.md) 5 章）。v0.30 まで起こらなかった 5 件
  （T27・C34/C35・G40・P19・P32）は、起こるようになったので停止コードを付けた（分類は変えていない）。停止コード 22 → 37 件、未解決の裁定 28 → 38 件。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 29 件。match 21・differences 8。どれも処理に影響しない）。

### 見つけた事項

- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.31 の章と [held-cards-v0.31.md](held-cards-v0.31.md) 4.1。


## v0.32 で加えたもの（山札からベンチに出す・ダメージカウンターでダメージが決まる・与えたぶん回復するワザの 13 枚）

依頼の 13 枚を、必要な共通の処理だけを加えて対応にしました（対応ポケモン 106 → 119。ワザの登録 176 → 202）。カードごとの結果・共通の処理・規定と根拠・
止める場面・互換性・検証は [bench-search-counter-drain-v0.32.md](bench-search-counter-drain-v0.32.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_bench_search_counter_drain_v0_32.py（以下「単体」）・tests/test_bench_search_counter_drain_v0_32_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 13 枚の 26 のワザの登録（型と値）・写しとの一致・処理に使う文面（kyuura の印刷の文面）・採用の記録・外部照合・進化の名前の完全一致・同じ名前の別のカード | kyuura データの採用（card_sources.json） | 単体 `CardDataTest` |
| 山札からベンチに出す: 選べるもの（名前・たねポケモン）・決定の持ち主と数・不正な答え・ベンチに空きがないと使えない・山札に対象がない・手札を通らない・場に出た番と進化の制限・山札を切る乱数・こんらん・公開する情報・相手のワザとして使う・書き出し | 印刷の文面・p.309・p.310（既存の記録の再利用。4.1 章） | 単体 `BenchFromDeckTest` |
| じたばた・ヨガのポーズ: カウンター 0 個と複数・弱点・プラスパワー・きぜつ・コインがないこと・CD4 の止まる場合と隣の止まらない場合 | 印刷の文面・p.320・p.321・いかりのスーパーパンチ・からてチョップの記録（4.2 章） | 単体 `CounterDamageTest` |
| きゅうけつ: 回復の量（最終ダメージ ÷ 10）・上限（のっている数）・相手のきぜつ・ダメージを与えなかったとき・はんげき・メガドレインの半分のまま | 印刷の文面・p.319〜p.321・v0.4d・C16（4.3 章） | 単体 `FullDrainTest` |
| 26 のワザ × 相手 5 × 自分のダメージ 2 × こんらん 2 × コイン 3 の 1,560 盤面で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 36 局で、13 枚・26 のワザをどれも使い、山札からベンチに出し、きゅうけつで回復し、監査がすべて通る | — | 対戦 |
| 共通の処理の変更（`engine._enter_play` の本体を `zones.enter_play` に移した・`Drain` の `full`）で、v0.31 までのカードの動きが変わらない | 固定した v0.31（`3a21551`）との 1 歩ごとの比較 | tools/engine_lockstep.py（[bench-search-counter-drain-v0.32.md](bench-search-counter-drain-v0.32.md) 8 章） |

### 原典未確認・未解決

- 新しい未解決の裁定は CD4 の 1 件（上の「裁定が未解決」の表）。停止コード 37 → 38 件、未解決の裁定 38 → 39 件。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 13 件。match 12・differences 1。処理に影響しない）。

### 見つけた事項

- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.32 の章。

## v0.33 で加えたもの（CD4 の再検討と、相手のエネルギーをトラッシュする・コインで失敗する／ダメージを与えられない・控えにもダメージを与えるワザの 15 枚）

v0.32 の CD4 を既存の記録で再検討し（決まらないので未解決のまま）、依頼の 15 枚を、必要な共通の処理だけを加えて対応にしました（対応ポケモン 119 → 134。
ワザの登録 202 → 230）。再検討の記録・カードごとの結果・共通の処理・規定と根拠（OE1〜OE9・CG1〜CG5・PS1〜PS5・BD1〜BD12）・止める場面・互換性・検証は
[cd4-opponent-energy-coins-v0.33.md](cd4-opponent-energy-coins-v0.33.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_cd4_opponent_energy_coins_v0_33.py（以下「単体」）・tests/test_cd4_opponent_energy_coins_v0_33_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 28 のワザの登録（型と値）・写しとの一致・処理に使う文面（kyuura の印刷の文面）・採用の記録・外部照合・進化の名前の完全一致・同じ名前の別のカード・登録の確かめの拒否・要素の並び | kyuura データの採用（card_sources.json） | 単体 `CardDataTest`・`ReusedTypeTest` |
| CD4: 止まる場合（相手の控えにカウンター）と隣の止まらない場合が v0.32 と同じ | 再検討の記録（2 章） | 単体 `Cd4Test` |
| 相手のエネルギーカードのトラッシュ: 選ぶ人・選べるもの・ダメージのあと・対象がないとき（コインなし）・きぜつ・「ダメージを受けない」状態・バリアー・「とうめい」 | 印刷の文面・p.309・p.321・既存の記録（OE1〜OE9） | 単体 `OpponentEnergyDiscardTest` |
| つのでつつく（ダメージを与えないのは失敗ではない）・ドリルタックル（2 枚とも「おもて」）・失敗するワザ・「ダメージを受けない」相手のコイン・「とうめい」のコインの順番 | 印刷の文面・p.323・既存の記録（CG1〜CG5） | 単体 `CoinGateTest` |
| からではさむ: 1 枚のコイン・「ダメージを受けない」相手のマヒ・バリアー（HC3）・再付与・きぜつ | 印刷の文面・既存の記録（PS1〜PS5） | 単体 `CloysterTest` |
| ミニじしん（自分の控え全員・弱点・抵抗力なし・プラスパワー・ディフェンダー・はんげき・こんじょう・「とうめい」・控えのきぜつ）・かけぬける（コイン・選ぶ・控えがいない・相手のきぜつ・不正な答え・こんじょうの写し・エンジンの未対応の場面） | 印刷の文面・p.257・p.309・p.320・既存の記録（BD1〜BD12・5.5 章） | 単体 `OwnBenchDamageTest`・`CoinBenchDamageTest` |
| 28 のワザ × 相手 6 × 自分のダメージ 2 × こんらん 2 × コイン 3 の 2,016 盤面で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 36 局で、15 枚・28 のワザをどれも使い、相手のエネルギーカードをトラッシュし、控えにダメージを与え、監査がすべて通る。拒否のあとに続けた回数を停止と分けて数える | — | 対戦 |
| 共通の処理の変更（`FailOnTails`・`Damage` の `local_gate`・`BenchDamage`・`DiscardOpponentEnergy`・控えへのダメージの計算）で、v0.32 までのカードの動きが変わらない | 固定した v0.32（`f8563c3`）との 1 歩ごとの比較 | tools/engine_lockstep.py と作業用の道具（[cd4-opponent-energy-coins-v0.33.md](cd4-opponent-energy-coins-v0.33.md) 8 章） |

### 原典未確認・未解決

- CD4 は未解決のまま（上の「裁定が未解決」の表）。新しい未解決の裁定はなく、停止コード 38 件・未解決の裁定 39 件のまま。
- エンジンの未対応: かけぬけるで「ダメージを受けたとき」の効果が残っていて控えを選ぶ決定が要る場面（`UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER`。研究の対応表の
  停止コードには入れない）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。match 13・differences 2。処理に影響しない）。
- v0.32 の文書の「CD4 が 8 回」は、拒否のあった局の数（拒否は 9 回）で、どれも拒否のあと対戦を続けた件数でした（停止で終わった局ではない。2.4 章）。

### 見つけた事項

- ねばりつく・じごくがため（`CoinBonusDamageAndParalyze`）はバリアーの相手にもコインを投げ、同じ形のからではさむは HC3 で止める（扱いがそろっていない。既存の
  カードの挙動を変えないため直していない。7 章）。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.33 の章。

## v0.34 で加えたもの（バリアーに対するコインの見直し・ダメージのあとの決定をまたぐ処理と、14 枚）

「ワザをうけない」状態（バリアー）の相手へのコインを、コインが決めるものの意味からそろえ（ねばりつく・じごくがためも HC3 で止める）、ダメージのあとに決定を出すワザで
「ダメージを受けたとき」の効果を決定をまたいで運ぶようにし（v0.33 の `UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER` を解消）、依頼の 15 枚のうち 14 枚を、必要な共通の
処理だけを加えて対応にしました（対応ポケモン 134 → 148。ワザの登録 230 → 257）。ガルーラ（PMCG2-046）は保留。整理・規定（TP1〜TP4・NK1〜NK5）・互換性・検証は
[barrier-resume-coin-bonus-v0.34.md](barrier-resume-coin-bonus-v0.34.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_barrier_resume_coin_bonus_v0_34.py（以下「単体」）・tests/test_barrier_resume_coin_bonus_v0_34_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 14 枚の 27 のワザの登録（型と値）・写しとの一致・処理に使う文面（kyuura の印刷の文面）・採用の記録・外部照合・進化の名前の完全一致・同じ名前の別のカード・保留のガルーラ | kyuura データの採用（card_sources.json） | 単体 `CardDataTest` |
| バリアーのコイン: ねばりつく・じごくがため・くさいガスは HC3、「ダメージを受けない」相手には投げる、自分へのダメージ・効果を決めるコインは投げる、ダメージだけのコインは v0.4b のコード、止まる型が要素の並びから決まる | CR-STICKY-VS-PREVENTED・UQ-COIN-IN-NULLIFIED-ELEMENT・v0.4b・v0.31・v0.33 の記録（2 章） | 単体 `BarrierCoinTest` |
| 決定をまたぐ送る効果: 順番（控えへのダメージのあと）・不正な答え・複製と pickle の再開・重複しない・運ぶ値の不変条件・C18・先読みの方法の一致 | p.89・v0.10・v0.18d の案 B（3 章） | 単体 `CarryAcrossDecisionTest`、tests/test_cd4_opponent_energy_coins_v0_33.py `test_decision_after_damage_trigger_is_carried` |
| 特殊などく: 新しく・同じ量・通常のどくから（止める）・特殊などくから通常のどく・ほかの特殊状態と重複・ポケモンチェックの 20 ときぜつ・両方のきぜつ・進化で消える・書き出し | p.322（v0.3a の 13〜15。5 章） | 単体 `SpecialPoisonTest` |
| なきつく: 2 段階・0 以下・このカードだけ・次の自分の番の始めに消える・控え（止める）・つるぎのまいと重なる（未対応で止める）・バリアー・進化で消える | 印刷の文面・p.321・v0.4b の消える契機（6.2） | 単体 `GrowlTest` |
| こうそくいどう・かえんほうしゃ・みずでっぽう・いかりくるう・くさいガス・かみなりパンチ・あばれる・テレポート・たまなげMAX・たすけをよぶの境界 | 印刷の文面・既存の記録（6 章） | 単体 `RapidashTest` ほか |
| 27 のワザ × コイン 2 で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 36 局で、14 枚・27 のワザをどれも使い、監査がすべて通る。拒否のあとに続けた回数を停止と分けて数える | — | 対戦 |
| 共通の処理の変更で、v0.33 までのカードの動きが、意図して変えた 2 つの場面のほかは変わらない | 固定した v0.33（`382fed4`）との比較と、変えた場面の個別の確かめ | tools/engine_lockstep.py と作業用の道具（[barrier-resume-coin-bonus-v0.34.md](barrier-resume-coin-bonus-v0.34.md) 8 章） |

### 原典未確認・未解決

- 新しい未解決の裁定は TP3・NK5 の 2 件（上の「裁定が未解決」の表）。停止コード 38 → 40 件、未解決の裁定 39 → 41 件。
- エンジンの未対応: 同じ 2 段階に「その数にする」効果とほかの効果が重なったときの順番の決定（`UNSUPPORTED_DAMAGE_STEP_ORDER`。v0.35 で、ダメージの要素では順番の決定を出すようにした）。たまなげMAX のエネルギー 13 枚から
  （`UNSUPPORTED_PREFLIGHT_LIMIT`。既存の上限。v0.35 で、先読みが「おもて」の数でまとめて試すようにして解消した）。v0.33 の `UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER` は外した。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。採用の 14 件は match 12・differences 2（処理に影響しない）、
  保留のガルーラは挙動に影響する違い）。

### 見つけた事項

- ガルーラ（PMCG2-046）の「こどものおつかい」のコインの有無が kyuura と pcg-search.com で違う（保留。kyuura への報告事項）。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.34 の章。

## v0.35 で加えたもの（可変枚数のコインの先読み・ダメージの計算の順番の決定と、5 枚）

結果を「おもて」の数だけで使うコインを、宣言の前の先読みが「おもて」の数でまとめて試すようにし（たまなげMAX のエネルギー 13 枚からの
`UNSUPPORTED_PREFLIGHT_LIMIT` を、上限の数を変えずに解消）、p.321 の同じ段階に順番によって結果が変わる変更効果が重なったときの順番の決定
（`damage_step_order`）を加え（v0.34 の `UNSUPPORTED_DAMAGE_STEP_ORDER` を、決定を出せる場面で解消）、依頼の 5 枚を対応にしました（対応ポケモン 148 → 153。
ワザの登録 257 → 267）。v0.34 の 2 つの「エンジンの未対応」（上の v0.34 の章）は、ここで解消しました。まとめる条件・順番の決定の仕様・カードごとの結果・
互換性・検証は [coin-groups-damage-order-v0.35.md](coin-groups-damage-order-v0.35.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_coin_groups_damage_order_v0_35.py（以下「単体」）・tests/test_coin_groups_damage_order_v0_35_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 5 枚の 10 のワザの登録（型と値）・写しとの一致・処理に使う文面（kyuura の印刷の文面）・採用の記録・外部照合・進化の名前の完全一致・新しい持続する効果の型・保留のガルーラ | kyuura データの採用（card_sources.json） | 単体 `CardDataTest` |
| まとめた先読みと 1 枚ずつの先読みの答えが同じ（受け付け・コード・理由の文・結果）、ぜんりょくとっしんの組、`CoinFlipDamage` はまとめない、並びを使うコインはまとめない、コインのあとのカードの選び方はまとめない | 2 章（先読みの約束は v0.15c・v0.16c のまま） | 単体 `CoinGroupTest` |
| たまなげMAX の 12・13・20・40 枚: 試した結果の数（エネルギーの数 + 1）・実際の処理のコイン・乱数・ログ・まとめない処理との一致・入力が変わらない | 2.5 | 単体 `ExeggutorBoundaryTest` |
| 順番の計算: 加える・その数にする・数をかける、順番で変わるときだけ順番が要る、選ぶプレイヤーは段階で決まる、正しくない順番 | p.321・SC15（3 章） | 単体 `DamageCalculationOrderTest` |
| 順番の決定: 選ぶプレイヤー・選択と最終ダメージ・決定のない場面・不正な答え・保存と復元・先読みの方法の一致・自分へのダメージ・つるぎのまい・不変条件・決定を出せない呼ぶ側 | 3 章 | 単体 `StepOrderDecisionTest` |
| きあいだめ（期間・連続の使用・ベンチにもどる・進化・きぜつ・自分へのダメージ・まねる効果）・あわあわ・ドわすれ（選ぶプレイヤー・ワザの位置・期限・入れ替えと進化・バリアーととうめい・不正な答え）・はかいのうず・ウォーターパンチ・3ぼんのしっぽ・ぜんりょくとっしん | 印刷の文面・既存の記録（4 章） | 単体 `FocusEnergyTest` ほか |
| 10 のワザ × コイン 2 で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 36 局で、5 枚・10 のワザをどれも使い、順番の決定が自然に起こり、監査がすべて通る | — | 対戦 |
| 共通の処理の変更で、v0.34 までのカードの動きが、受け付けるようになった 1 つの場面のほかは変わらない | 固定した v0.34（`2d0f60f`）との比較と、その場面の個別の確かめ | tools/engine_lockstep.py と作業用の道具（[coin-groups-damage-order-v0.35.md](coin-groups-damage-order-v0.35.md) 8 章） |

### 原典未確認・未解決

- 新しい未解決の裁定はありません（停止コード 40 件・未解決の裁定 41 件のまま）。
- エンジンの未対応: れんぞくファイヤーボールの炎 13 枚から（`UNSUPPORTED_PREFLIGHT_LIMIT`。トラッシュするカードの選び方をまとめないため）。決定を出せない
  呼ぶ側（控えへのダメージ・返す効果のダメージ・v0.13 の約束で書いたワザ・前の要素の結果を運べない並び）での順番（`UNSUPPORTED_DAMAGE_STEP_ORDER`。今の
  カードでは起こらない）。きあいだめ・あわあわをまねる効果（`UNSUPPORTED_COPIED_ATTACK`）。ダメージの要素のあとの窓の中の決定（v0.18d の DEFER）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 5 件とも match）。

### 見つけた事項

- 固定した v0.34 との比較で、順番の決定のない計算でもログ `damage` の `modifiers` の並びが変わっていたことを見つけ、v0.34 と同じ並びにもどしました
  （v0.35 の作業の途中の誤り。コミットしたコードには含まれない）。
- ガルーラ（PMCG2-046）は v0.34 の保留のまま（v0.68 で、利用者が示した訂正を当てはめて対応にした）（kyuura への報告事項。[data-provenance.md](data-provenance.md) の v0.34 の章）。

## v0.36 で加えたもの（p.309 の手順 4 のコイン・「にげる」ことができない効果・自分を山札にもどす効果と、11 枚）

p.309 のワザを使う手順 4「ワザを失敗させたりワザの内容を変えてしまう効果」のコイン（持続する効果 `AttackCoinCheck`。すなかけ・えんまく・サンダーフラッシュ・
しんきろう）、「にげる」ことができない効果（`CannotRetreat`。アイスバーン・わしづかみ。拒否 `RETREAT_PREVENTED`）、自分と自分についているすべてのカードを
山札にもどす効果（キョウのドガースの「くもがくれガス」。きぜつではない）を加え、依頼の 11 枚を対応にしました（対応ポケモン 153 → 164。ワザの登録 267 → 286）。
まねるワザで「ドわすれ」をまねると内部エラーになる v0.35 の不具合を、エンジンの未対応（`UNSUPPORTED_COPIED_ATTACK`）として扱うように直しました。
規定と根拠（AC1〜AC14・RL1〜RL5・RD1〜RD12）・カードごとの結果・互換性・検証は [sand-attack-retreat-lock-v0.36.md](sand-attack-retreat-lock-v0.36.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_sand_attack_retreat_lock_v0_36.py（以下「単体」）・tests/test_sand_attack_retreat_lock_v0_36_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 手順 4 のコイン: 8 つのワザの効果・「おもて」で続き「うら」でワザの失敗（番は終わる）・ワザのコインより前・「1回できえる」（サンドのすなかけだけ）・はたらく番と期限・宣言できないワザでコインを投げない・ベンチ／進化／きぜつで消える・与えたポケモンが場をはなれても消えない・HP 以上／バリアー／「ダメージを受けない」相手・決定のあとの再開で投げ直さない | p.309 の手順 4・p.323 の 12、kyuura の印刷の文面（AC1〜AC14） | 単体 `AttackCheckTest` |
| AC6（こんらん）・「おもて」の先の問いで、コインの前・宣言の前に止まる | AC6・RD9 | 単体 `AttackCheckTest` |
| 「にげる」の拒否（エネルギー・コインの前）・ポケモンいれかえとテレポートは制限しない・期限・進化・ワザは制限しない | 印刷の文面・p.311・p.325（RL1〜RL5） | 単体 `RetreatLockTest` |
| くもがくれガス: 「うら」・「おもて」の順番（ダメージのあと）ともどすカード・持続する効果を消す・控えがいなければ負け・RD9・Z23・はんげきできぜつしたとき・バトル場に出す決定の持ち主と不正な答え・保存と再開・カードの数 | 印刷の文面・p.311・p.313・p.322（RD1〜RD12） | 単体 `DeckReturnTest` |
| サンダーアタック（1 枚のコイン）・マシンガンドリル（5 枚）・みだれひっかき（3 枚）・スモッグ・へなへなタックル・進化元の名前の完全一致 | 印刷の文面 | 単体 `ExistingEffectTest` |
| まねるワザ（えんまく・アイスバーン・くもがくれガスをまねる、効果の発生源はまねたポケモン）・ドわすれのまねの修正 | v0.31 の `CopyOpponentAttack` | 単体 `CopyTest` |
| 不変条件・書き出し・拒否で状態が変わらない（先読みの方法ごと） | — | 単体 `IntegrityTest` |
| 11 枚の 19 のワザの登録（型と値）・写しとの一致・文面の違うワザを混ぜない・採用の記録・外部照合 | kyuura データの採用（card_sources.json） | 単体 `CardDataTest` |
| すべてのワザ × コインの結果で、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 36 局で、11 枚・19 のワザをどれも使い、手順 4 の「おもて」と「うら」・「1回できえる」・「にげる」の拒否・山札にもどす処理が起こり、監査がすべて通る。ログの監査が崩したログを見つける | — | 対戦 |
| 共通の処理の変更で、v0.35 までのカードの動きが変わらない | 固定した v0.35（`3730b3f`）との比較 | tools/engine_lockstep.py と作業用の道具（[sand-attack-retreat-lock-v0.36.md](sand-attack-retreat-lock-v0.36.md) 9.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は AC6・RD9 の 2 件（上の「裁定が未解決」の表）。停止コード 40 → 42 件、未解決の裁定 41 → 43 件。くもがくれガスでダメージを与えない
  場合（RD8）は既存の Z23（`UNRESOLVED_EFFECT_AFTER_NO_DAMAGE`）。
- エンジンの未対応: まねた「ドわすれ」（`UNSUPPORTED_COPIED_ATTACK`）。2 つ以上の手順 4 の効果（今の対応カードでは起こらない。`RuntimeError`。v0.45 で、スミをかけるの期限のない効果で起こるようになったので、AC13 の停止コード `UNRESOLVED_MULTIPLE_ATTACK_CHECKS` にした）。ダメージの要素の
  あとの窓の中の決定（v0.18d の DEFER）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 11 件。match 8・differences 3（句読点・かなと漢字・サイトの
  転記の欠けだけで、処理に影響しない））。

### 見つけた事項

- まねるワザで「ドわすれ」をまねると、効果を与えたワザの位置がまねたポケモンのワザと合わず、不変条件の違反（`StateIntegrityError`）になっていた（v0.35 の
  不具合）。エンジンの未対応として宣言の前に拒否するようにした。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.36 の章（AC6・RD9 が kyuura の未解決の一覧にない。pcg-search.com の書き方の違い）。

## v0.37 で加えたもの（既存の効果の再利用を中心にした 15 枚）

依頼の 15 枚（サイホーン PMCG2-030・化石の秘密のベトベター PMCG3-003・ロケット団のイーブイ PMCG4-049・タケシのサンド PMCG5-043・ナツメのスリープ PMCG6-045・
ライチュウ PMCG1-038・ダグトリオ PMCG1-056・ニョロゾ PMCG1-028・ニョロボン PMCG1-033・化石の秘密のアーボ PMCG3-001・タケシのイワーク PMCG5-048・ニャース PMCG2-036・
キョウのモンジャラ PMCG6-009・カスミのコイキング PMCG5-028・ペルシアン PMCG2-039）を対応にしました（対応ポケモン 164 → 179。ワザの登録 286 → 314）。既存の型が
受け付ける説明の書き方に同じ意味の書き方だけを加え、ダメージのないワザ・ダメージのあとに自分の効果のあるワザを既存の要素の組み合わせで表す 6 つの型を加えました。
カードごとの結果・文面の違いの扱いと根拠・共通の処理・互換性・検証は [fifteen-reused-effects-v0.37.md](fifteen-reused-effects-v0.37.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_fifteen_reused_effects_v0_37.py（以下「単体」）・tests/test_fifteen_reused_effects_v0_37_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 28 のワザの登録（型と値）・写しとの一致・採用の記録と外部照合・化石の秘密のベトベターは v0.8 の照合の記録の最新の説明 | kyuura データの採用（card_sources.json）・card_verification.json（p.47） | 単体 `CardDataTest` |
| 文面の違い（こうそくいどう・じしん・ドわすれ・かみつく・みずでっぽう・にらみつける・あんじをかける・ちいさくなる）の受け付けと、意味の違う書き方の拒否。登録を除くと 15 枚とも未対応 | 同じ意味の既存の書き方・記録（2 章） | 単体 `TextVariantTest` |
| にらみつける・あんじをかける（コインの「おもて」で次の相手の番にワザを使えない。期限・HC3・「ダメージを受けない」相手） | 印刷の文面・v0.31 の `CannotAttack` | 単体 `CannotAttackTest` |
| ベトベト・ちいさくなる（8 段階で 20 へる。効果は受ける。どくは変えない。期限・にげる・進化） | 照合の記録の最新の説明・p.321 | 単体 `FossilGrimerTest` |
| すなかけ（手順 4 のコイン）・すなじごく（「にげる」の拒否・期限） | v0.36 の型・印刷の文面 | 単体 `SandTest` |
| こうそくいどう（自分の「ワザをうけない」）・かみなり（「うら」で自分に 30） | v0.34 の型・印刷の文面 | 単体 `RaichuTest` |
| じしん（相手に 70、自分の控え全員に 10。プラスパワーは控えを変えずディフェンダーは変える）・JS1 の止める場合と止めない場合・ミニじしんは変わらない | 印刷の文面・JS1 | 単体 `EarthquakeTest` |
| ドわすれ（決定の持ち主・不正な答え・保存と再開・使えないワザ）・おうふくびんた・みずでっぽうの HC4・うずしお | 印刷の文面・v0.35・v0.31・v0.33 の型 | 単体 `PoliwagLineTest` |
| どくえき・うなりごえ（ダメージなし。コインの「おもて」で特殊状態。同じ文面のダメージのあるワザとの区別・HC3・「ダメージを受けない」相手） | 印刷の文面 | 単体 `StatusWithoutDamageTest` |
| ねこにこばん（ダメージ → コイン → 引く）・つるでさがす（コイン → 2 枚引く）・山札が足りないとき・相手の「ワザをうけない」状態やきぜつでも引く・ねむりごな | 印刷の文面・p.312 | 単体 `DrawTest` |
| しんだふり（ダメージも効果も受けない。かたまるとの区別） | 印刷の文面・v0.31 の `AttackBarrier` | 単体 `PlayDeadTest` |
| かみつく（2 段階で 10 へる・ペルシアンだけ・次の自分の番の始めに消える・HP 以上／バリアーの相手には与えない） | 印刷の文面・v0.34 の `ReducedDamageToSource` | 単体 `BiteTest` |
| まねるワザ（ドわすれは未対応で決定は待ったまま・自分の効果はまねたポケモンに・じしんはまねたポケモンのタイプで JS1） | v0.31・v0.36 | 単体 `CopyTest` |
| 進化元は名前の完全一致（4 系統。サカキのニャースからペルシアンには進化できない） | p.310 | 単体 `EvolutionTest` |
| 不変条件・書き出し・拒否で状態が変わらない・コインの数と乱数 | — | 単体 `IntegrityTest` |
| 28 のワザ × コインの結果 × 控えで、先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 48 局で、15 枚・28 のワザをどれも使い、それぞれの効果が起こり、監査がすべて通る | — | 対戦 |
| 共通の処理の変更で、v0.36 までのカードの動きが変わらない | 固定した v0.36（`b2d6a26`）との比較 | tools/engine_lockstep.py と作業用の道具（[fifteen-reused-effects-v0.37.md](fifteen-reused-effects-v0.37.md) 8.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は JS1 の 1 件（上の「裁定が未解決」の表）。停止コード 42 → 43 件、未解決の裁定 43 → 44 件。
- エンジンの未対応: まねた「ドわすれ」（v0.36 から `UNSUPPORTED_COPIED_ATTACK`）。
- カードデータは kyuura の採用で、採用の 14 枚はガイドブックとは照合していません（pcg-search.com の照合は 15 件。match 14・differences 1（ペルシアンの【】だけで、
  処理に影響しない））。

### 見つけた事項

- v0.36 まで形だけを確かめていた 3 つの型（`CannotAttackOnHeads`・`ReduceDamageNextTurn`・`ExtraEnergyDamageMixed`）は、意味の違う書き方のワザも登録できた。
  v0.37 で、受け付ける書き方を一覧にした（登録済みのカードの分類は変わらない）。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.37 の章（JS1 が kyuura の未解決の一覧にない。ペルシアンの【】）。

## v0.38 で加えたもの（控えへのダメージ・入れ替え・同じコインの複数の効果・軽減・山札にもどる効果の 15 枚）

依頼の 15 枚（フリーザー PMCG3-023・サワムラー PMCG3-039・エリカのモンジャラ PMCG5-006・タケシのロコン PMCG5-017・タケシのゴルバット PMCG5-008・アーボック PMCG3-004・
サイドン PMCG2-033・カツラのポニータ PMCG6-028・カツラのギャロップ PMCG6-030・キョウのピジョン PMCG6-070・キョウのビードル PMCG6-001・サカキのニドリーナ PMCG6-012・
ナツメのポリゴン PMCG6-066・ケーシィ PMCG4-031・キョウのポッポ PMCG6-067）を対応にしました（対応ポケモン 179 → 194。ワザの登録 314 → 343）。既存の要素の組み合わせと、
要素の小さな項目（`Element.has_target`・`ForceSwitch.local_coin`・`SelfSwitch.local_coin`・`SelfPersistent.gate`・`ChosenBenchDamage.required`・`ReturnSelfToDeck` の
`discard_attached`・`shuffle`）と、場をはなれたあとの 2 つの要素（`PromoteFromBench`・`RevealPokemonFromDeck`）で 14 の型を加えました。カードごとの結果・共通の処理・
規定と根拠・互換性・検証は [bench-switch-combined-v0.38.md](bench-switch-combined-v0.38.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_bench_switch_combined_v0_38.py（以下「単体」）・tests/test_bench_switch_combined_v0_38_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 29 のワザの登録（型と値）・写しとの一致・採用の記録と外部照合・engine.py と resolution/ にカード id の分岐がない・GK1 は 1 つの問いと 1 つのコード | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 説明の文面は登録したワザの印刷の文面と完全に同じものだけを受け付ける（のびるキックとのびるつるの条件の文の違いを含む） | 印刷の文面 | 単体 `TextTest` |
| 進化元は名前の完全一致（6 系統。名前の似た別のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| のびるキック（使うための条件 `NO_OPPONENT_BENCH`）・のびるつる（控えがいなくても使え、何もしない）・ほのおのわ・控えへのダメージの計算（プラスパワーは変えずディフェンダーは変える）・はんげきの時点 | 印刷の文面・p.309・p.257・v0.33・CR-COUNTERATTACK-TIMING | 単体 `ChosenBenchTest` |
| かいてんひこう・ふぶき（面ごとの控え・控えがいなければ投げない・自分の控えのきぜつはワザのあと）・ふみあらす（同じコイン）・「ワザをうけない」「ダメージを受けない」相手へのコイン | 印刷の文面・p.309・v0.34 の `void_coin_question`・v0.4b | 単体 `SpreadTest` |
| いかくこうげき（相手が選ぶ・特殊状態が消える・対象がなければ投げない・HC3・T19b） | 印刷の文面・v0.4d・p.311・p.322 | 単体 `ForceSwitchTest` |
| げきとつ（順番・控えがいなくても自分に 20・同時のきぜつ・GK1 で止める場合と止めない場合） | 印刷の文面・CR-ENERGY-CONVERSION-ORDER・p.324・GK1 | 単体 `RamTest` |
| けりにげ（自分が選ぶ・対象がなければ投げない） | 印刷の文面・v0.34・CR-COUNTERATTACK-KO-ATTACKER | 単体 `SelfSwitchTest` |
| こうそくひこう・きけんなはり・どくばりタックル（同じコイン・順番・はんげき・HC3） | 印刷の文面・v0.31・v0.34・CR-COUNTERATTACK-TIMING | 単体 `SameCoinTest` |
| バリアアタック（8 段階で 10 へる・期限・はんげきで HP 以上なら与えない） | 印刷の文面・v0.31 の `DamageReduction`・p.321 | 単体 `BarrierAttackTest` |
| いなくなる（順番・ついているカードはトラッシュ・1 回だけ切る・きぜつではない・交代・控えがいなければ負け・くもがくれガスとの行き先の違い） | 印刷の文面・v0.36 の RD1〜RD12 | 単体 `VanishTest` |
| でんれい（順番・途中の交代・山札をさがす決定の持ち主と選べるもの・不正な答え・控えがいないとき・選べるものがないとき・保存と再開） | 印刷の文面・v0.36・v0.32・v0.24 | 単体 `MessengerTest` |
| まねるワザ（のびるキックの条件・でんれい／いなくなるは重なったカード全体・げきとつ・ふぶき） | v0.31・v0.32・v0.36 の RD2 | 単体 `CopyTest` |
| 途中の決定ごとの不変条件・書き出し・pickle・渡した状態を変えない・拒否の原子性 | — | 単体 `IntegrityTest` |
| 先読みの 3 つの方法の結果が同じ・コインは 1 枚 | v0.15c・v0.16c・v0.35 の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 48 局で、15 枚・29 のワザをどれも使い、それぞれの効果が起こり、監査がすべて通る | — | 対戦 |
| 共通の処理の変更で、v0.37 までのカードの動きが変わらない | 固定した v0.37（`beb7b0d`）との比較 | tools/engine_lockstep.py と作業用の道具（[bench-switch-combined-v0.38.md](bench-switch-combined-v0.38.md) 9.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は GK1 の 1 件（上の「裁定が未解決」の表）。停止コード 43 → 44 件、未解決の裁定 44 → 45 件。
- エンジンの未対応として残ったものはありません（v0.38 のワザは、まねるワザとしても処理する。ドわすれのまねは v0.36 からの `UNSUPPORTED_COPIED_ATTACK` のまま）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。すべて match）。

### 見つけた事項

- 仕上げの検証の途中で、ふみあらすを控えのいない「ダメージを受けない」「ワザをうけない」相手に使う場面でコインを投げていたことに気づき、対象のない要素を
  `void_coin_question` に渡さないように直した（v0.4b の問いで止める。v0.38 のワザだけに関わる）。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.38 の章（GK1 が kyuura の未解決の一覧にない）。

## v0.39 で加えたもの（じばく・控えへのダメージ・場のポケモンの数でダメージが決まるワザの 15 枚）

依頼の 15 枚（コイル PMCG1-036・レアコイル PMCG1-039・マタドガス PMCG3-006・レアコイル PMCG3-025・ピカチュウ PMCG2-024・ライチュウ PMCG3-024・マルマイン PMCG2-025・
キョウのドガース PMCG6-008・カスミのニョロボン PMCG6-039・コイル PMCG4-026・プクリン PMCG2-045・ニドクイン PMCG2-013・キョウのマタドガス PMCG6-016・ポッポ PMCG1-059・
エリカのパラス PMCG5-004）を対応にしました（対応ポケモン 194 → 209。ワザの登録 343 → 368）。既存の要素の組み合わせと、要素の小さな項目（`BenchDamage` の
`same_type_as_opponent_active`・`exclude_type`、`ChosenBenchDamage.weakness_resistance` の `None`）と、2 つの新しい部品（相手の控えから最大 N 匹を選ぶ要素
`ChosenBenchDamages`、場のポケモンの数を基本となるダメージに加える値 `PrintedPlusPokemonCount`）で 10 の型を加えました。カードごとの結果・共通の処理・規定と根拠・
互換性・検証は [selfdestruct-spread-count-v0.39.md](selfdestruct-spread-count-v0.39.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_selfdestruct_spread_count_v0_39.py（以下「単体」）・tests/test_selfdestruct_spread_count_v0_39_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 25 のワザの登録（型と値）・写しとの一致・採用の記録と外部照合（12 件 match・3 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない・GS1 は 1 つのコード・JS1 は同じ問い | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 説明の文面は登録したワザの印刷の文面と同じものだけを受け付ける（第1弾と第3弾のじばく、スパークとほのおのわ、ふぶきとおならガスの違いを含む） | 印刷の文面 | 単体 `TextTest` |
| 進化元は名前の完全一致（9 系統。名前の似た別のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| じばく（順番・量・自分へのダメージは計算した量でディフェンダーで残る・第1弾の JS1・第3弾は弱点・抵抗力なし・同時のきぜつのサイドとバトル場に出す順番・控えがいなければ負け・「ダメージを受けない」相手・はんげきの時点と `counterattack_skipped`・控えのゴーストのとうめい） | 印刷の文面・p.309・p.320・p.321・p.323〜p.325・p.311・v0.2f・v0.3d・CR-COUNTERATTACK-TIMING・CR-TRANSPARENCY-BENCH | 単体 `SelfDestructTest` |
| ソニックブーム（相手の弱点・抵抗力だけを計算しない。プラスパワー・ディフェンダー・「ダメージを受けない」・とうめいはそのまま） | 印刷の文面・p.321 | 単体 `SonicBoomTest` |
| スパーク（選ぶ人・選べるもの・選ぶ控えごとの JS1・すべてで JS1 なら宣言の前・控えがいなければ決定なし・不正な答え） | 印刷の文面・v0.37 の JS1・v0.31 の HC9 の形 | 単体 `SparkTest` |
| ギガスパーク（1〜min(3, 控えの数) 匹・0 匹は GS1 で決定は待ったまま・重複と多すぎる答え・控えがいなければ決定なし・選ぶ控えごとの先読み（C18）・はんげきの時点・保存と再開） | 印刷の文面・p.309・GS1 | 単体 `GigaSparkTest` |
| ビリビリ（同じタイプ・お互いの控え・いちばん上のカードのタイプ・JS1）・ウォーターリング（水以外・お互いの控え） | 印刷の文面・p.311 の「色（タイプ）」・p.310・JS1 | 単体 `TypeFilteredBenchTest` |
| おならガス（1 枚のコイン・お互いの控え・控えがいなければ投げない） | 印刷の文面・v0.38 の `has_target` | 単体 `FartGasTest` |
| 場のポケモンの数（名前の完全一致・進化したポケモンは 1 匹・自分のベンチ／自分の場・基本となるダメージ・先読みも同じ数） | 印刷の文面・p.310・p.321 | 単体 `CountDamageTest` |
| とつぜんばくはつ（同じコインで追加と自分への 30・「ダメージを受けない」相手にも投げる・はんげきの時点）・どくどくガス（特殊などく 20・TP3・HC3）・きけんなほうし（同じコインで控えとどく・片方だけが無効や対象なしの場合・HC3）・かぜおこし（相手が選ぶ入れ替え） | 印刷の文面・v0.3a・v0.34・v0.31・v0.38・v0.4d | 単体 `SuddenExplosionTest`・`ToxicGasTest`・`DangerousSporeTest`・`GustTest` |
| まねるワザ（25 のワザ × 3 匹で内部のエラーにならない・自分へのダメージと数える場はまねたポケモンの側・GS1） | v0.31・v0.32 | 単体 `CopyTest` |
| 途中の決定ごとの不変条件・書き出し・pickle・渡した状態を変えない・拒否の原子性（JS1・GS1・TP3） | — | 単体 `IntegrityTest` |
| 先読みの 3 つの方法の結果が同じ・コインは 1 枚 | v0.15c・v0.16c・v0.35 の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 48 局で、15 枚・25 のワザをどれも使い、それぞれの効果が起こり、監査がすべて通る（ギガスパークの 1・2・3 匹、どくどくガスのポケモンチェックの 20 を含む） | — | 対戦 |
| v0.38 までのカードの動きが変わらない | 固定した v0.38（`0f6f601`）との比較 | tools/engine_lockstep.py と作業用の道具（[selfdestruct-spread-count-v0.39.md](selfdestruct-spread-count-v0.39.md) 10.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は GS1 の 1 件（上の「裁定が未解決」の表）。停止コード 44 → 45 件、未解決の裁定 45 → 46 件。
- 説明に「弱点・抵抗力」に関係なくのない控えへのダメージ（第1弾のじばく・スパーク・ビリビリ）は v0.37 の JS1 と同じ問い（新しい問いを加えていない）。
- エンジンの未対応として残ったものはありません（v0.39 のワザは、まねるワザとしても処理する）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。12 件 match・3 件は処理に影響しない違い）。

### 見つけた事項

- ログの監査（tests/log_audit.py）の特殊などくの量の確かめが、v0.34 のどくどく（`DamageAndSpecialPoison`）だけを見ていたので、どくどくガスでどく状態にしたログの
  量 20 を通常のどくの 10 と比べて失敗していた。確かめの対象にどくどくガス（`DamageThenSpecialPoisonOnHeads`）を加えた（エンジンの処理は変えていない）。
- 変異 M10（v0.15d）の置きかえる前の文字列が、ギガスパークの先読みの答えの行と同じになり 2 か所に現れたので、直前の注を含めた文字列にして 1 か所に直した
  （同じ誤りを入れる。tools/mutants.py）。
- kyuura への報告事項は [data-provenance.md](data-provenance.md) の v0.39 の章（GS1 が kyuura の未解決の一覧にない・ポッポのワザの名前）。

## v0.40 で加えたもの（場の数・条件付きの効果・入れ替え・カードの移動の 15 枚）

依頼の 15 枚（キョウのズバット PMCG6-005・キョウのゴルバット PMCG6-014・わるいマタドガス PMCG4-011・わるいスリーパー PMCG4-037・サカキのニドラン♂ PMCG6-004・
サカキのニドリーノ PMCG6-013・サカキのニドキング PMCG6-021・サカキのニドクイン PMCG6-020・わるいゴーリキー PMCG4-042・わるいカイリキー PMCG4-044・
エリカのウツドン PMCG5-011・カスミのシードラ PMCG5-034・タケシのマンキー PMCG5-045・マンキー PMCG4-039・オコリザル PMCG2-031）を対応にしました（対応ポケモン
209 → 224。ワザの登録 368 → 396）。既存の要素の再利用と、5 つの新しい要素（山札から好きなだけベンチに出す `BenchFromDeckAny`・ワザを使うための条件
`OwnCountersAtLeast`・条件つきでワザを使えなくする `OpponentAttackLockWhileSourceActive`・相手の対戦ポケモンを山札にもどす `ReturnOpponentToDeck`・山札を切る
`ShuffleDeck`）、新しい値（`PokemonCountTimes`・`TailsOfOpponentBenchCoins`・`PrintedPlusBonusIfDefenderDamaged`・`AmountIfOwnBenchNamed`・`PrintedPlusBonusOnAllHeads`）、
新しい持続する効果の型 `CannotAttackWhileSourceActive` で 12 の型を加えました。カードごとの結果・共通の処理・規定と根拠・SG1・互換性・検証は
[count-condition-switch-return-v0.40.md](count-condition-switch-return-v0.40.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_count_condition_switch_return_v0_40.py（以下「単体」）・tests/test_count_condition_switch_return_v0_40_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 28 のワザの登録（型と値）・写しとの一致・採用の記録と外部照合（8 件 match・7 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない・SG1 は 1 つのコードで既存の問いを再利用する | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 説明の文面は登録したワザの印刷の文面と同じものだけを受け付ける（ひきずりだすとさそってとかすのかっこの違いを含む） | 印刷の文面 | 単体 `TextTest` |
| 進化元は名前の完全一致（11 系統。名前の似た別のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| むれでおそう（選ぶ数 0〜min(空き, 選べるもの)・出したら 1 回だけ切る・0 枚は切らない・出したあとの場の数・名前の完全一致・不正な答え・保存と再開） | 印刷の文面・p.310・v0.32・v0.39 | 単体 `GroupAttackTest` |
| みんなでばくはつ（お互いの場の名前の合う数・名前の合うポケモンそれぞれに 20・ダメージの要素ごとの計算・同時のきぜつ・はんげきの時点・控えは JS1） | 印刷の文面・p.309・p.320・p.321・v0.2c・v0.2e・v0.37 | 単体 `ExplosionTest` |
| ベンチをあやつる（相手が投げる・相手の控えの数・「うら」の数・弱点・抵抗力なし・控えがいなければ投げない・v0.4b の問い） | 印刷の文面・p.321・v0.4b | 単体 `OpponentCoinsTest` |
| いかりのいちげき（カウンター 2 つ以上・こんらんのコインの前に拒否）・つのでえぐる（相手の対戦ポケモンのカウンター） | 印刷の文面・p.309・p.320 | 単体 `CountersConditionTest`・`HornDrillTest` |
| すごむ（最大 HP 50 以下・効果を与えたポケモンがバトル場にいる間だけ `ATTACK_PREVENTED`・突風ではなれると使える・SG1・進化とにげるで消える・期限・とうめいとバリアー・書き出し） | 印刷の文面・v0.4b・v0.31・SG1 | 単体 `IntimidateTest` |
| ラブラリアット（「うら」で失敗・ベンチのサカキのニドキングで 100・名前の完全一致・v0.4b の問い） | 印刷の文面・p.321・p.323 | 単体 `LoveLariatTest` |
| ひきずりだす・さそってとかす（相手の控えが条件・ワザを使ったプレイヤーが選ぶ・新しい対戦ポケモンへのダメージ・防御効果とはんげき・入れ替える前のポケモンのバリアー・T27・不正な答えと保存） | 印刷の文面・v0.4d・v0.31・v0.9 | 単体 `DragOutTest` |
| つまみだす（相手の控えが条件・すべてのカードを持ち主の山札に・切る・きぜつではない・相手がバトル場に出す・持続する効果を消す・とうめいとバリアー） | 印刷の文面・v0.36 | 単体 `FlingTest` |
| きぜつばり・ひまつぶし・いたずら（バリアーでも相手の山札を切る）・あばれまわる（自分のこんらん・「ダメージを受けない」相手にも投げる） | 印刷の文面・v0.31・v0.34 | 単体 `StingTest`・`ShuffleTest`・`RampageTest` |
| まねるワザ（28 のワザ × 3 匹で内部のエラーにならない・使うための条件はまねる側の約束どおり・すごむはまねる元のサカキのニドキングに効果がない） | v0.31・v0.32 | 単体 `CopyTest` |
| 途中の決定ごとの不変条件・書き出し・pickle・渡した状態を変えない・拒否の原子性 | — | 単体 `IntegrityTest` |
| 先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c・v0.35 の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 48 局で、15 枚・28 のワザをどれも使い、それぞれの効果が起こり、監査がすべて通る（むれでおそうの出す・出さない、すごむによる拒否、つまみだす、ベンチをあやつるの相手のコインを含む） | — | 対戦 |
| v0.39 までのカードの動きが変わらない | 固定した v0.39（`ffb941c`）との比較 | tools/engine_lockstep.py と作業用の道具（[count-condition-switch-return-v0.40.md](count-condition-switch-return-v0.40.md) 10.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は SG1 の 1 件（上の「裁定が未解決」の表）。停止コード 45 → 46 件、未解決の裁定 46 → 47 件。
- みんなでばくはつの控えへのダメージは v0.37 の JS1、つまみだすの同じワザで HP 以上になる場合は v0.36 の RD9、ひきずりだす・さそってとかすの 2 匹の「とうめい」は
  v0.9 の T27 と同じ問い（新しい問いを加えていない）。
- むれでおそうの 0 枚は選び出さない（山札を切らない）ことは、印刷の文面の読み方としてエンジンが決めた実装上の判断です（原典で確かめた規定ではない）。
- エンジンの未対応として残ったものはありません（v0.40 のワザは、まねるワザとしても処理するか、決まったコードで拒否する）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。8 件 match・7 件は処理に影響しない違い）。

### 見つけた事項

- 既存の動作の変更: 突風で、すごむの効果を与えたポケモンを、効果がはたらく番にバトル場にもどす答えを SG1 で止めるようにした（それ以外の突風は同じ）。
- ログの監査（tests/log_audit.py）の「1 回のワザで同じポケモンへのダメージの要素は 1 つ」の確かめを、登録の要素の数で確かめるようにした（みんなでばくはつは相手の
  対戦ポケモンに 2 つ）。

## v0.41 で加えたもの（回復・ダメージカウンターの移動・特殊状態の変化を中心とする 15 枚）

依頼の 15 枚（クサイハナ PMCG2-009・ウツボット PMCG2-016・シードラ PMCG3-020・わるいペルシアン PMCG4-048・カツラのファイヤー PMCG6-035・ヤドン PMCG4-032・
エリカのナゾノクサ PMCG5-002・エリカのナゾノクサ PMCG5-003・エリカのクサイハナ PMCG5-009・ナツメのコダック PMCG6-036・ナツメのゴルダック PMCG6-038・
ナツメのモルフォン PMCG6-022・ナツメのヤドラン PMCG6-048・エリカのプリン PMCG5-058・R団のミュウツー PMCG6-055）を対応にしました（対応ポケモン 224 → 239。
ワザの登録 396 → 425）。回復の要素 `HealCounters`・ダメージカウンターを相手にのせる `ShiftCountersToOpponent`・取り替える `SwapCounters`・特殊状態を選ぶ
`ChosenStatus`・山札からエネルギーをつける `AttachFromDeck` と、値 `PrintedMinusIfDefenderDamaged`・コインの面 `AtLeast` を加え、18 の型を加えました。決定の種類
`select_special_condition`・`attach_from_deck` を加えました。カードごとの結果・共通の処理・規定と根拠・CX1・互換性・検証は
[heal-counter-status-v0.41.md](heal-counter-status-v0.41.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_heal_counter_status_v0_41.py（以下「単体」）・tests/test_heal_counter_status_v0_41_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 29 のワザの登録（型と値）・写しとの一致・採用の記録と外部照合（14 件 match・1 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない・CX1 は 1 つのコードで既存の問いを再利用する | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 説明の文面は登録したワザの印刷の文面と同じものだけを受け付ける（さそうかおりの「選び」・シードラのこうそくいどうとみずでっぽうの書き方を既存の型に加えた） | 印刷の文面 | 単体 `TextTest` |
| 進化元は名前の完全一致（8 枚。同じ名前の 2 枚のエリカのナゾノクサのどちらからも。名前の似た別のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| 回復（のっている数まで・0 個は効果を受けない・ダメージを与えなくても回復する・「はんげき」で HP 以上なら回復しない・同じコインの「おもて」の数で全員・お互いの場の全員・「ワザをうけない」状態と「とうめい」・T27・いねむりは回復の対象がなくてもねむり） | GR-2000-P320-RECOVERY・GR-2000-P309-ATTACK-PROCEDURE・GR-2000-P321-PREVENTED-ELEMENTS・v0.9 | 単体 `HealTest` |
| ダメージシフト（1 つずつとりのぞいて合計をのせる・ダメージではない（弱点・プラスパワー・ディフェンダー・「ダメージを受けない」状態・はんげき）・きぜつとサイド・こんじょうは使えない・自分の控えのとうめい・CX1） | GR-2000-P320-COUNTER-MOVE・p.309・p.324・v0.11 | 単体 `CounterShiftTest` |
| チェンジダメージ（取り替える前の双方の数・同じなら何もしない・どちらかのきぜつ・「ダメージを受けない」状態は関係しない・CX1） | GR-2000-P320-COUNTER-MOVE・p.324 | 単体 `SwapTest` |
| 特殊状態の分岐と選択（くさいにおい・へんなこな・ミラクルかふんの決定（4 つ・不正な答え・保存と再開・マヒの再付与）・こまったねんりき・げんかくおんぱ・さいみんはどう・HC3・T19b） | 印刷の文面・p.322・v0.3b・v0.34 | 単体 `StatusTest` |
| ダメージの要素のあとのワザ全体のコイン（ねこにこばん・げんかくおんぱ）は「はんげき」のあと | CR-COUNTERATTACK-TIMING | 単体 `CoinAfterDamageTest` |
| ようかいえき・さそうかおり・ゆうわく・どくのつめ・ひのとり（RD9・Z23・控えがいなければ負け）・ひなたぼっこ（つける・つけない・ない・不正な答え・山札を切る・回数に数えない）・きあいずつき・やさしいパンチ・シードラ | 印刷の文面・v0.31・v0.35・v0.36 | 単体 `RetreatLockOnHeadsTest`・`LureTest`・`PhoenixFlameTest`・`SunbathTest`・`HeadbuttLockTest`・`PulledPunchTest`・`SeadraTest` |
| まねるワザ（29 のワザ × 3 匹で内部のエラーにならない・ゆうわくの条件はまねる側の約束どおり・きあいずつきはエンジンの未対応・回復とひなたぼっこはまねたポケモンに） | v0.31・v0.35 | 単体 `CopyTest` |
| 途中の決定ごとの不変条件・書き出し・pickle・渡した状態を変えない・拒否の原子性 | — | 単体 `IntegrityTest` |
| 先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c・v0.35 の約束 | 単体 `PreflightParityTest` |
| 正式な開始から 72 局で、15 枚・29 のワザをどれも使い、それぞれの効果が起こり、監査がすべて通る（回復・のせる・取り替える・ミラクルかふんの 4 つ・ひのとりで山札にもどす・ひなたぼっこのつける／つけない・きあいずつきの拒否を含む） | — | 対戦 |
| v0.40 までのカードの動きが変わらない | 固定した v0.40（`cbc5515`）との比較 | tools/engine_lockstep.py と作業用の道具（[heal-counter-status-v0.41.md](heal-counter-status-v0.41.md) 10.2） |

### 原典未確認・未解決

- 新しい未解決の裁定は CX1 の 1 件（上の「裁定が未解決」の表）。停止コード 46 → 47 件、未解決の裁定 47 → 48 件。
- ひのとりは v0.36 の RD9・v0.17b の Z23、相手への効果だけを決めるコインは HC3・T19b、シードラのみずでっぽうは HC4、まねるワザは HC9、2 匹の「とうめい」は T27、
  ミラクルかふんのマヒは v0.3b の再付与の問いと同じ問い（新しい問いを加えていない）。
- 実装上の判断（印刷の文面の読み方としてエンジンが決めたもの。原典で確かめた規定ではない）: ミラクルかふんで選ぶのはワザを使ったプレイヤー、ひなたぼっこで
  つけない・選べるものがない場合も山札を切る。
- エンジンの未対応: まねるワザのきあいずつき（`UNSUPPORTED_COPIED_ATTACK`。番をまたぐ効果をワザの位置で記録するため）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。14 件 match・1 件は処理に影響しない違い）。

### 見つけた事項

- 既存の不具合の修正: ダメージの要素のあとのワザ全体のコイン（v0.37 のねこにこばん）を「はんげき」などの「ダメージを受けたとき」の効果を持つ相手に使うと、v0.40
  までは内部エラーになっていた。効果をコインの前に処理するようにした（[heal-counter-status-v0.41.md](heal-counter-status-v0.41.md) 3.5 節）。
- 既存の型 `SwitchOpponentActive`（かどわかす）の `check` を、形だけでなく説明の書き方で確かめるようにした（登録しているワザは変わらない）。
- ログの監査（tests/log_audit.py）の `attack_heal` を、1 回のワザに 1 回からポケモンごとに 1 回に広げ、とりのぞいてよいポケモンを登録の実装で確かめるようにした。

## v0.42 で加えたもの（回復・カウンター操作と特殊能力を持つ進化系統を中心とする 15 枚・特殊能力の決定と再開と使用後の処理）

依頼の 15 枚（ナツメのルージュラ PMCG6-052・ラフレシア PMCG2-014・ヤドラン PMCG3-028・ゲンガー PMCG3-031・エリカのラフレシア PMCG5-014・ナツメのケーシィ PMCG6-043・
ナツメのユンゲラー PMCG6-047・カイリュー PMCG3-043・エリカのウツボット PMCG5-015・わるいユンゲラー PMCG4-034・わるいフーディン PMCG4-035・メノクラゲ PMCG3-011・
ドククラゲ PMCG3-017・エリカのピッピ PMCG5-060・エリカのピクシー PMCG5-065）を、どのワザも、どの特殊能力も登録して対応にしました（対応ポケモン 239 → 254。
ワザの登録 425 → 446・特殊能力の登録 12 → 20）。宣言して使う特殊能力の処理の途中の決定（再開先 `"power"`）・「自分の番ごとに1回」の宣言のときの記録・使用後の
きぜつとサイドと勝ち負けとバトル場に出す処理（`resolution.after_power`。続き `continue_turn`）・自動的にはたらく反応（ぼうぎょかふん。効果の定義の
`active_only`）を加え、ワザの要素 `ChosenOpponentHealThenDraw`・`ReturnOwnEnergyToHand`・`CountersToRemainingHp`・`EvolveFromDeck`・`ReturnOwnPokemonToHand` と
`SelfSwitch` の `optional`・`after_damage` を加えました。決定の種類 `remove_counters`・`return_energy` を加えました。カードごとの結果・共通の処理・規定と根拠・
PW1・PW2・互換性・検証は [power-decisions-v0.42.md](power-decisions-v0.42.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_power_decisions_v0_42.py（以下「単体」）・tests/test_power_decisions_v0_42_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 21 のワザと 8 つの特殊能力の登録（型と値）・写しとの一致・採用の記録と外部照合（12 件 match・3 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない・新しい問いは PW1・PW2 だけ | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 進化元は名前の完全一致（収録の弾で制限しない。ヤドランは 2 枚のヤドンから、わるいユンゲラーは 2 枚のケーシィから。似た名前のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| 特殊能力はワザではない（番が終わらない・こんらんのコインを投げない）・「自分の番ごとに1回」は宣言のときに記録・何度でも使える特殊能力・決定と再開・不正な答え・説明ごとの特殊状態の制限（どくは制限しない）・かがくへんかガス | p.311・p.323・v0.5・v0.8・v0.31 | 単体 `PowerFlowTest` |
| 使用後の処理（のろいで控え・対戦ポケモンがきぜつ → サイド → 相手が出す → 同じ番の MAIN にもどる・のろいで勝つ・おくびょうで空いたバトル場はサイドなしで出す・きぜつさせない特殊能力の確認の漏れは不変条件で止める） | p.311・p.323〜p.324・v0.7 | 単体 `AfterPowerTest` |
| ヒーリング（コイン → 選ぶ → 1 つ・HC8・ベンチから）・へんなこうどう（1 個・`WOULD_KNOCK_OUT` など）・のろい（ダメージの計算と「ダメージを受けたとき」の効果がない・ワザを防ぐ状態は当てはまらない・拒否）・かけつける・かおりのわな（PW1・SG1）・ぶっしつこうかん（PW2）・おくびょう（その番に出したら使えない）・ぼうぎょかふん（ねむりでもきぜつしてもはたらく・ベンチと 0 ダメージでははたらかない・ダメージのあと効果のコインの前） | 印刷の文面・card_differences（PMCG3-043）・GR-2000-P320-COUNTER-MOVE・CR-COUNTERATTACK-TIMING | 単体 `HealingTest`・`StrangeBehaviorTest`・`CurseTest`・`StepInTest`・`SweetTrapTest`・`MatterExchangeTest`・`CowardiceTest`・`DefensivePollenTest` |
| よいおこない・はなびらのまい・エネループ（ダメージの前に手札へ）・ライフダウン・マインドショック（相手の弱点・抵抗力だけ）・テレポートブラスト（のぞむなら）・つきのちから（山札から進化・制限は通常の進化と同じ）・ようせいのきせき（手札にもどす・きぜつではない）・だきつく・クラゲばり | 印刷の文面・v0.4a・v0.36・v0.39・Z23 | 単体 `AttackTest` |
| 途中の決定ごとの不変条件・渡した状態を変えない・特殊能力の処理でも同じ・先読みの 3 つの方法の結果が同じ | v0.15c・v0.16c・v0.35 の約束 | 単体 `IntegrityTest` |
| まねるワザ（21 のワザで内部のエラーにならない） | v0.31・v0.35 | 単体 `CopyTest` |
| 正式な開始から 60 局で、15 枚・21 のワザ・8 つの特殊能力をどれも使い、のろいのきぜつのあと・おくびょうのあとに同じ番にもどり、監査がすべて通る（監査がこわしたログを見つけることも確かめる） | — | 対戦 |
| v0.41 までのカードの動きが変わらない | 固定した v0.41（`3a412d0`）との比較 | tools/engine_lockstep.py と作業用の道具（[power-decisions-v0.42.md](power-decisions-v0.42.md) 10 章） |

### 原典未確認・未解決

- 新しい未解決の裁定は PW1・PW2 の 2 件（上の「裁定が未解決」の表）。停止コード 47 → 49 件、未解決の裁定 48 → 50 件。
- 既存の問いの再利用: ヒーリングの HC8、よいおこない・ようせいのきせきの HC5、エネループの HC1、テレポートブラストの Z23、かおりのわなの SG1、ライフダウンの
  HC3・T19b、2 匹の「とうめい」の T27、つきのちから（`UNRESOLVED_EVOLUTION_HP`）。CX1 は、のろい・へんなこうどう（特殊能力の効果）には当たらない。
- 実装上の判断（原典で確かめた規定ではない）: へんなこうどうの 1 回の使用で 1 個（ダメージスワップの S3 と同じ）、ヒーリングはコインのあとに選ぶ（文面の順番）、
  決定するのは使ったプレイヤー（よいおこない・つきのちから・ようせいのきせき・テレポートブラストはワザを使ったプレイヤー）。
- エンジンの制限: 特殊能力の処理で 2 匹以上が同時にきぜつする場合・「きぜつしたとき」の特殊能力が 2 つ以上の場合は `RuntimeError`（今の対応カードでは起こらない）。
  決定のあとにさらに決定を出す特殊能力・ワザの途中に使える特殊能力は加えていない（v0.18d の窓の途中の決定は DEFER のまま）。
- カイリューの［かけつける］の処理に使う文面は kyuura の card_differences の記録で、LD- がない（報告事項）。カードデータは kyuura の採用で、ガイドブックとは照合して
  いません（pcg-search.com の照合は 15 件。12 件 match・3 件は処理に影響しない違い）。

### 見つけた事項

- 内部の整理（結果は同じ。固定した v0.41 との比較で確かめた）: しぜんになおるの回数の記録を宣言のときに移した、通常の進化の確認を `evolution.evolution_block` に
  まとめてワザによる進化と共通にした、`DiscardOwnEnergy.run` の決定の種類を要素の `decision_kind` にした。
- 形式 1 の書き出しは、特殊能力の途中の決定（再開先 `"power"`）を `ValueError` にする（v0.41 までは起こらない状態。黙って落とさない）。

## v0.43 で加えたもの（宣言して使う特殊能力 6 つと、場に出たときに使う特殊能力 3 つを持つ 9 枚・場に出たときの特殊能力の入口）

依頼の 9 枚（わるいクサイハナ PMCG4-006・スリープ PMCG4-033・ヒトカゲ PMCG4-012・エリカのマダツボミ PMCG5-010・マチスのレアコイル PMCG5-040・わるいハクリュー PMCG4-052・
わるいゴルバット PMCG4-009・わるいヤドラン PMCG4-036・わるいカイリュー PMCG4-053）を、どのワザも、どの特殊能力も登録して対応にしました（対応ポケモン 254 → 263。
ワザの登録 446 → 455・特殊能力の登録 20 → 29）。宣言して使う 6 つ（くさいかふん・えんかくさいみん・ほのおをもらう・ようぶんきゅうしゅう・エナジーチャージ・
しんかのひかり）は v0.42 の特殊能力の共通の処理をそのまま使い、場に出たときに 1 度だけ使える特殊能力（こっそりかみつく・つりあげる・てしたをよぶ）の入口
（決定 `entry_power`。`effects.EntryPower`・`offer_entry_power`。手札から進化させたとき・ポケモン育て屋さんで重ねたとき。ポケモン育て屋さんのときは `return_to` で
トレーナーの処理にもどる）を加えました。ワザの要素 `ChosenOpponentPokemonDamage`（ふらふらとぶ）と、決定の種類 `move_energy`・`recover_pokemon` を加えました。
カードごとの結果・共通の処理・経路ともどり方・規定と根拠・PW3・PW4・互換性・検証は [declared-entry-powers-v0.43.md](declared-entry-powers-v0.43.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_declared_entry_powers_v0_43.py（以下「単体」）・tests/test_declared_entry_powers_v0_43_games.py（以下「対戦」）です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 9 枚の 9 のワザと 9 つの特殊能力の登録（型と値）・特殊能力の登録を除くと未対応・写しとの一致・採用の記録と外部照合（8 件 match・1 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない・新しい問いは PW3・PW4 だけ | kyuura データの採用（card_sources.json）・pcg-search.com | 単体 `CardDataTest` |
| 進化元は名前の完全一致（収録の弾で制限しない。似た名前のカードからは進化できない） | p.310 | 単体 `EvolutionTest` |
| くさいかふん・えんかくさいみん（「おもて」は相手・「うら」は自分の対戦ポケモン・自分の番ごとに 1 回（「うら」でも）・特殊状態の制限・ワザを防ぐ効果は関係しない） | 印刷の文面・p.311・p.322・v0.42 | 単体 `CoinConditionTest` |
| ほのおをもらう・ようぶんきゅうしゅう（1 回で 2 枚・PW3）・エナジーチャージ（バトル場だけ・回数の制限なし）・HC10 | 印刷の文面・v0.5・v0.31 | 単体 `EnergyMoveTest`・`SoakUpTest`・`EnergyChargeTest` |
| しんかのひかり（今進化できるかでしぼらない・見せて手札に加えて切る・PW3） | 印刷の文面・v0.24 | 単体 `EvolutionaryLightTest` |
| 使う機会（決定の形・待つ間の拒否・保存と復元・使わない・機会が過ぎたあとは使えない・1 度だけ・ガスでは機会がない・不変条件） | 印刷の文面・p.311・p.323 | 単体 `EntryPowerTest` |
| こっそりかみつく（特殊能力のダメージ: 弱点・抵抗力・ディフェンダー・「ダメージを受けない」状態・とうめい・はんげき・ぼうぎょかふん・こんじょうは関係しない・きぜつとサイドと相手が出す・勝ち） | CR-COUNTERATTACK-IS-POWER-DAMAGE・CR-RESTLESS-SLEEP-NOT-ATTACK-CALCULATION・v0.42 | 単体 `SneakAttackTest` |
| つりあげる（同じ名前の別のカードも選べる・重複は拒否・トラッシュにポケモンがない）・てしたをよぶ（PW3・ポケモン育て屋さんの経路とトラッシュへのもどり・出したポケモンはその番に進化できない） | 印刷の文面・v0.12・v0.25・v0.32・p.310 | 単体 `ReelInTest`・`SummonMinionsTest` |
| つきのちから（わるいカイリューは PW4・「手札から」の特殊能力は機会がない・宣言する特殊能力は止めない・どれも選ぶと止めるなら宣言の前） | p.309・v0.4a・v0.42 | 単体 `MoonPowerRouteTest` |
| ふらふらとぶ（相手の場のどのポケモンも選べる・バトル場はプラスパワーを計算する）・のびるつる・既存の型のワザ | 印刷の文面・p.320 | 単体 `AttackTest` |
| 途中の決定ごとの不変条件・渡した状態を変えない・pickle・カードの保存則・先読みの 3 つの方法の結果が同じ・まねるワザ | v0.15c・v0.16c・v0.35 の約束 | 単体 `IntegrityTest`・`CopyTest` |
| 正式な開始から 48 局で、9 枚・9 のワザ・9 つの特殊能力をどれも使い（使う機会は使う・使わないの両方）、こっそりかみつくのきぜつのあと・ポケモン育て屋さんの経路のあとに同じ番にもどり、監査がすべて通る（監査がこわしたログを見つけることも確かめる） | — | 対戦 |
| v0.42 までのカードの動きが変わらない | 固定した v0.42（`1e0d340`）との比較 | tools/engine_lockstep.py と作業用の道具（[declared-entry-powers-v0.43.md](declared-entry-powers-v0.43.md) 10 章） |

### 原典未確認・未解決

- 新しい未解決の裁定は PW3・PW4 の 2 件（上の「裁定が未解決」の表）。停止コード 49 → 51 件、未解決の裁定 50 → 52 件。
- 既存の問いの再利用: エナジーバーンで「炎」になっているエネルギーカードの HC10、つきのちからの `UNRESOLVED_EVOLUTION_HP`（重ねられるカードがどれも止まる場合を
  宣言の前に止める問いを加えた）。えんかくさいみんで両方の対戦ポケモンがねむりになる場合は、ポケモンチェックの既知の停止（`UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`）。
- 実装上の判断（原典で確かめた規定ではない）: ほのおをもらう・ようぶんきゅうしゅうでこのカード自身のエネルギーは選べない、エナジーチャージの 0 枚は使えない、
  つりあげるの 0 枚は使わないことで表す、選ぶのは使ったプレイヤー、つけかえる順番は場の並び。
- エンジンの制限: 場に出たときの特殊能力の入口は進化の経路（手札から・ポケモン育て屋さん）だけ（たねポケモンの場に出たときの特殊能力は今の対応カードにない）。
  ポケモン育て屋さんの経路で特殊能力の処理のあとにきぜつ・バトル場に出す決定が来る組み合わせは起こらないので `RuntimeError`。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 9 件。8 件 match・1 件はわるいゴルバットの特殊能力の書き方の違い
  （処理に影響しない））。

### 見つけた事項

- v0.42 の潜在的な不具合の修正: つきのちからで重ねられる山札の進化カードがどれも選ぶと止める場合に、選べる答えのない決定を出していた（今のカードの HP では
  起こらない）。ワザの宣言の前に止めるようにした（[declared-entry-powers-v0.43.md](declared-entry-powers-v0.43.md) 4.3 節）。
- 決定の不変条件の「答えられる選択」の数を、使う機会の決定（`entry_power`）だけ 0 にした（使わないがいつも答えになる）。

## v0.44 で加えたもの（検索・進化・1 度だけ使えるワザのポケモン 14 枚とトレーナーのサカキ）

依頼の 15 枚（ディグダ PMCG4-038・ニャース PMCG4-047・エリカのフシギダネ PMCG5-007・カスミのヒトデマン PMCG5-027・コイキング PMCG4-020・キョウのコクーン PMCG6-011・
キョウのスピアー PMCG6-018・カモネギ PMCG1-063・サカキのコイキング PMCG6-037・サカキのギャラドス PMCG6-040・ナツメのバリヤード PMCG6-046・カツラのマンキー PMCG6-056・
_____のラッキー PMCG6-075・サカキのペルシアン PMCG6-071・サカキ PMCG6-095）を、どのワザも、どの特殊能力も、トレーナーも登録して対応にしました（対応ポケモン 263 → 277。
ワザの登録 455 → 479・特殊能力の登録 29 → 31・トレーナーの登録 11 → 12）。場に出てから 1 度だけ使えるワザの記録（場のポケモンの `attacks_used_once`）・サカキの許可
（`evolution_permission_turn`）・特殊能力で山札のカードを重ねる進化・手札を山札にもどす要素・相手のトラッシュのカードを相手の山札の上にのせる要素などを加え、書き出しの
形式 11 を加えました。カードごとの結果・共通の処理・経路ともどり方・記録の方法・規定と根拠・FC1・TR1・GV1・互換性・検証は
[search-evolution-once-attacks-v0.44.md](search-evolution-once-attacks-v0.44.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_search_evolution_once_attacks_v0_44.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 24 のワザ・2 つの特殊能力・トレーナーの登録（型と値）・特殊能力・トレーナーの登録を除くと未対応・採用の記録と外部照合（14 件 match・1 件は処理に影響しない名前の違い）・engine.py と resolution/ にカード id の分岐がない | kyuura データの採用（card_sources.json）・pcg-search.com | `CardDataTest` |
| じめんにもぐる・こばんなげ（相手の場のどのポケモンも選べる・弱点・抵抗力に関係なく・不正な答えは状態を変えない・控えのきぜつとサイド） | 印刷の文面・v0.43 | `ChooseTargetTest`・`InteractionTest` |
| おつかい（0〜1 枚・見せて切る・トレーナーがないとき）・わるいいたずら（相手の山札の一番上・切らない・トラッシュが空ならコインなし） | 印刷の文面・p.309・v0.24 | `SearchTest` |
| てじな（2 段階・GS1・FC1・0 枚の基本エネルギー・手札なし・保存と再開。v0.252 から、手札をもどす答えを受け付けて確定し、もどしたあと実際に足りないときだけ FC1 の途中停止。[v0.252](stated-cards-short-w44-v0.252.md)）・ラッキーたまご（「おもて」2 枚引く・「うら」2 枚もどして切る・FC1） | 印刷の文面・p.309・p.312・v0.39・v0.127 の途中停止 | `HandToDeckTest`・`InteractionTest`・test_stated_cards_short_w44_v0_252 |
| スターブーメラン（手札にもどる・きぜつではない・RD9・控えなしで負け） | LD-PMCG5-027-ATK0・CR-SHELL-ATTACK-STAR-BOOMERANG・v0.36 | `StarBoomerangTest` |
| たきのぼりしんか・［うか］（通常の進化の制限・0〜1 枚・特殊能力は番が終わらない・自分の番ごとに 1 回・眠りなど・ガス・GV1 はコードのない問い） | 印刷の文面・p.310・v0.42・v0.8 | `DeckEvolutionTest`・`InteractionTest` |
| 1 度だけ使えるワザ（宣言のときに記録・コインやこんらんの「うら」でも使ったことになる・2 回目は `ATTACK_ALREADY_USED`・ベンチ・進化・まねるのはエンジンの未対応・形式 11） | p.323 の 12（v0.3d の A12）・印刷の文面 | `OnceAfterEntryTest` |
| サカキ（許可・同じ番の 2 回目の進化・最初の番の制限は残る・サカキのポケモンだけ・TR1・ポケモン育て屋さん・形式 11・番の終わりに消える）・［ボスをよぶ］（使う・使わない・PW3） | 印刷の文面・GR-2000-P307-CARD-OVER-RULE・v0.43 | `GiovanniTest` |
| どくどくえき（特殊などく 20）・しんけいどく（1 枚のコインでどくとマヒ）・あらしをよぶ（全員に 20）・りゅうのたつまき（きぜつしなければ入れ替え）・先読みの方法の一致 | 印刷の文面・v0.34・v0.40 | `OtherAttackTest` |
| 不変条件（ログのない記録・1 度だけ使えるワザでないワザの記録・サカキのポケモンでないポケモンの許可・前の番の許可）・カードの保存則 | — | `InvariantTest`・`InteractionTest` |
| 正式な開始からの対戦で、［ボスをよぶ］で手札に加えたサカキを使い、その許可で進化させる流れが起こり、32 局ですべてのワザが使われ、監査がすべて通る | — | `GameTest` |
| v0.43 までのカードの動きが変わらない | 固定した v0.43（`96a0f1d`）との比較 | tools/engine_lockstep.py と作業用の道具（[search-evolution-once-attacks-v0.44.md](search-evolution-once-attacks-v0.44.md) 11.2 節） |

### 原典未確認・未解決

- 新しい未解決の裁定は FC1・TR1（停止コード）と GV1（コードのない問い。今の対応カードでは起こらない）の 3 件（上の「裁定が未解決」の表）。停止コード 51 → 53 件、
  未解決の裁定 52 → 55 件。
- 既存の問いの再利用: スターブーメランの RD9、てじなの 0 枚の GS1、［ボスをよぶ］の PW3、たきのぼりしんか・［うか］の `UNRESOLVED_EVOLUTION_HP`。
- エンジンの未対応: 1 度だけ使えるワザを相手のワザとして使う（`UNSUPPORTED_COPIED_ATTACK`）。
- 実装上の判断（原典で確かめた規定ではない）: 手札から山札にもどす位置（一番下。あとで切る）・もどしたカードを見せない・てじなで見せる順番・ワザの効果で選ぶプレイヤー。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 15 件。14 件 match・1 件は _____のラッキーの名前の空欄の下線の数）。

## v0.45 で加えたもの（条件つきのダメージ・エネルギーの移動とトラッシュ・受けたダメージを返す効果などのポケモン 15 枚と GV1 の停止コード）

依頼の 15 枚（ゴースト（第1弾）PMCG1-047・カスミのタッツー PMCG5-024・カスミのジュゴン PMCG5-031・キョウのアーボ PMCG6-002・キョウのアーボック PMCG6-019・
キョウのベトベター PMCG6-007・わるいカメックス PMCG4-024・わるいレアコイル PMCG4-030・カツラのリザードン PMCG6-032・R団のサンダー PMCG6-042・イワーク PMCG1-054・
ラッタ PMCG1-062・R団のエビワラー PMCG5-054・タケシのイシツブテ PMCG5-047・サカキのニャース PMCG6-068）を、どのワザも登録して対応にしました（対応ポケモン 277 → 292。
ワザの登録 479 → 507）。第1弾のゴーストは v0.44 まで参照カードで、v0.9 の過去の原典照合の記録（p.160）の最新の説明で登録しました。手順 4 のコインの期限のない効果・
8 段階の「決まった数より小さければ 0 にする」効果・倍数とはたらくときのコインのある返す効果・抵抗力だけを計算しないダメージ・相手のエネルギーを相手の控えにつけかえる要素・
多いエネルギーをトラッシュする要素・相手の山札の一番上のカードを動かす要素などを加えました。同じ作業で、GV1 の内部エラーを停止コードにし（2 章）、v0.44 の文書の
ポケモン育て屋さんとサカキのペルシアンの誤りを訂正しました（3 章）。カードごとの結果・共通の処理・規定と根拠・GV1・AC13・互換性・検証は
[conditional-damage-energy-v0.45.md](conditional-damage-energy-v0.45.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_conditional_damage_energy_v0_45.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 15 枚の 28 のワザの登録（型と値）・文面の確かめ・登録を除くと未対応（第1弾のゴースト）・採用の記録と外部照合（11 件 match・4 件は処理に影響しない違い）・engine.py と resolution/ にカード id の分岐がない | v0.9 の照合の記録（p.160）・kyuura データの採用（card_sources.json）・pcg-search.com | `CardDataTest` |
| GV1（つきのちからで、この番に場に出して許可を受けたサカキのコイキングにサカキのギャラドスを重ねられる場面で停止コード。状態・乱数・ログは変わらない。前の番から場にいるポケモンは重ねられ、許可のないこの番のポケモンは選べない） | v0.44 の GV1 | `Gv1Test` |
| ゆめくい（相手がねむりでないとワザの失敗・こんらんの「うら」が先）・さいみんじゅつ | v0.9 の照合の記録の最新の説明・p.323 | `DreamEaterTest` |
| スミをかける（期限のない効果・それ以後のワザのたびのコイン・にげる・進化で消える・AC13（2 つ・えんまくとの重なり・AC6 より先）・HC3・T19b） | 印刷の文面・v0.36・p.322・p.323 | `LastingAttackCheckTest`・`InvariantTest` |
| こおりのつぶて（1 段階で 2 倍）・とっしん・とつぜんどく（2 枚とも「おもて」）・どくをためる・ポイズンパワー（自分のどくで 40 と相手のどく）・ベトベトハンド（入れ替えて新しい対戦ポケモンをどく） | 印刷の文面・p.321・p.322・v0.3a の 14 | `IceShardTest`・`PoisonTest` |
| ハイドロキャノン・ロケットタックル（自分にも 10・「おもて」でダメージを受けない）・ソニックブーム・じりょくせん（2 つの決定・効果がない場合・「とうめい」でトラッシュ・バリアー・保存と再開） | 印刷の文面・v0.4b・CR-TRANSPARENCY-ENERGY-BOMB と同じ読み方 | `DarkBlastoiseTest`・`DarkMagnetonTest` |
| ファイヤーブレス（多いエネルギーのトラッシュ・こんらんの「うら」）・かえんひこう・プラズマ・エレクトロバーン | 印刷の文面・RUL-ENERGY-DISCARD-ATTACKS の範囲・v0.31 | `BlainesCharizardTest`・`RocketsZapdosTest` |
| かたくなる（8 段階・しきい値・期限）・いかりのまえば（残りの HP の半分） | 印刷の文面・p.321 | `OnixRaticateTest` |
| クロスカウンター（持ち主のコイン・2 倍・「うら」・対象なし・期限・W24（v0.246 から、ほかのきぜつの判定の効果がなければ同じきぜつの処理）・まねるのはエンジンの未対応） | LD-PMCG5-054-ATK0・CR-SHELL-ATTACK-ATTACKER-PLUSPOWER・v0.13 | `CrossCounterTest` |
| たすけをよぶ（0〜1 枚・切る・「うら」・候補なし・ベンチに空きがない）・スパイラルショット・てつだうふり・ダブルひっかき | 印刷の文面・v0.32・v0.44 | `BrocksGeodudeTest`・`GiovannisMeowthTest` |
| 先読みの方法の一致・書き出し（形式 8 以降・v0.44 の形のまま）・写しても同じ | — | `PreflightAndFormatTest` |
| 正式な開始からの対戦で、15 枚のどのワザも使われ、じりょくせん・てつだうふり・たすけをよぶ・クロスカウンターの「おもて」と「うら」・かたくなるの 0 が起こり、監査がすべて通る | — | `GameTest` |
| v0.44 までのカードの動きが変わらない | 固定した v0.44（`7e8a930`）との比較 | tools/engine_lockstep.py と作業用の道具（[conditional-damage-energy-v0.45.md](conditional-damage-energy-v0.45.md) 9.2 節） |

### 原典未確認・未解決

- 新しい停止コードは GV1・AC13 の 2 件（上の「裁定が未解決」の表）。停止コード 53 → 55 件、未解決の裁定 55 → 56 件（GV1 は v0.44 から数えている）。
- 既存の問いの再利用: クロスカウンターの W24/S37、効果だけを決めるコインの HC3・T19b、こんらんの AC6、たすけをよぶの `BENCH_FULL`。
- エンジンの未対応: クロスカウンターを相手のワザとして使う（`UNSUPPORTED_COPIED_ATTACK`）。
- 実装上の判断（原典で確かめた規定ではない）: じりょくせんのつける控えが「とうめい」で受けないときのトラッシュ（CR-TRANSPARENCY-ENERGY-BOMB と同じ読み方）・
  ワザの効果で選ぶプレイヤー・たすけをよぶの 0 枚でも山札を切ること（v0.44 のおつかいと同じ読み方）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（第1弾のゴーストは v0.9 の照合の記録を再利用した）。特殊エネルギーの扱い（じりょくせん・
  ファイヤーブレス・エレクトロバーン）は、写しに特殊エネルギーがないので確かめていません。

## v0.46 で加えたもの（常にはたらく特殊能力を持つポケモン 8 枚と関連する 3 枚・常にはたらく特殊能力の共通の処理）

依頼の 11 枚（バリヤード PMCG2-027・エリカのミニリュウ PMCG5-063・エリカのフシギソウ PMCG6-010・わるいオコリザル PMCG4-041・ドードリオ PMCG2-040・
わるいベトベトン PMCG4-007・わるいラフレシア PMCG4-010・カビゴン PMCG2-047・エリカのフシギバナ PMCG6-017・エリカのタマタマ PMCG5-012・エリカのナッシー PMCG5-013）を、
kyuura データの採用で、どのワザも、どの特殊能力も登録して対応にしました（対応ポケモン 292 → 303。ワザの登録 507 → 521・特殊能力の登録 31 → 39）。常にはたらく特殊能力の
共通の処理（`effects.ContinuousPower`。はたらいているかの判定・ダメージの変更効果の収集・「にげる」のエネルギーの数・トレーナーを使えなくする効果・特殊状態にならない効果）と、
p.321 の段階の中の計算（しきい値以上なら 0・しきい値以上ならその数・半分の切り上げと切りすて）を加えました。カードごとの結果・共通の処理・規定と根拠・CP1・CP2・互換性・
検証は [continuous-powers-v0.46.md](continuous-powers-v0.46.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_continuous_powers_v0_46.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 11 枚の 14 のワザと 8 つの特殊能力の登録（型と値）・文面の確かめ・特殊能力の登録を除くと未対応・進化元（名前の完全一致）・採用の記録と外部照合・engine.py と resolution/ にカード id の分岐がない | kyuura データの採用（card_sources.json）・pcg-search.com | `CardDataTest` |
| 計算の操作（しきい値の 1 つ手前・ちょうど・1 つ先、切り上げ・切りすて、0 以下） | GR-2000-P321-DAMAGE-ORDER | `DamageOperationTest` |
| なぞのかべ（8 段階・ディフェンダーのあと・ダメージ以外の効果は受ける・特殊状態・ガス・ベンチ・特殊能力のダメージ）・ヨガのポーズ（相手の対戦ポケモンのカウンター。CD4 と書き方が違う） | 印刷の文面・p.321・GR-2000-P321-DAMAGE-ORDER | `MysteriousWallTest` |
| ふしぎなバリアー（たねポケモンからだけ・進化したポケモンは変えない・わるいねぞうの 20 → 10・特殊状態の時点） | 印刷の文面・p.321 | `StrangeBarrierTest` |
| くつろぐかおり（両方の対戦ポケモン・切り上げ・2/6/8 段階・自分と控えへのダメージ・ベンチでははたらかない・ワザの宣言の時点の特殊状態を決定をまたいで運ぶ・なきつくとの順番の決定・CP1 と隣・こんらんの 20・特殊能力のダメージ） | 印刷の文面・GR-2000-P321-DAMAGE-ORDER・GR-2000-P321-ATTACK-DAMAGE | `CalmingAromaTest` |
| きょうぼう（こんらんの時だけ +30・ガス・こんらん状態のワザはコインの前に止まる）・あばれくるう（ダメージのあと自分がこんらん・Z23） | 印刷の文面・v0.3c・v0.17b | `FrenzyTest` |
| にげるサポート・ねんちゃくえき（範囲・2 匹・CP2 と隣・特殊状態・場所・ガス・ポケモンいれかえは関係しない・ログ・公開の問い合わせ `retreat_cost`） | 印刷の文面・p.311 | `RetreatCostTest` |
| アレルギーかふん（両方のプレイヤー・手札から出す前の拒否で状態・乱数・ログが変わらない・特殊状態・ガス・ついているトレーナー・ポケモン育て屋さん）・はなびらのうず（同じ 3 枚のコイン） | 印刷の文面・p.310 | `AllergicPollenTest` |
| めんえき（4 つの特殊状態・コインは投げる・どく状態のカビゴン・TP3 を聞かない・すでにこんらんなら使えない・ガス・特殊能力で付ける特殊状態） | 印刷の文面・p.322 | `ImmunityTest` |
| せいちょう（手札の草エネルギーカード・通常の操作の回数に数えない・HC7）・かくさんソーラービーム（ちょうど 2 匹・FC1・控えなし）・リフレクター（切りすて・持続する効果・期限）・タマゴばくだん（失敗にしない）・サイコエクスチェンジ（もどしてから切って引く・山札不足） | 印刷の文面・v0.31・v0.44 | `GrowthAndSpreadTest`・`ExeggcuteTest`・`PsychicExchangeTest` |
| 相手のワザとして使う v0.46 のワザ・先読みの方法の一致・書き出し・複製・不変条件 | — | `CopyTest`・`PreflightAndFormatTest` |
| 正式な開始からの対戦で、11 枚のどのワザも使われ、8 つの特殊能力がはたらく場面とはたらかない場面が起こり、監査がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.46` |
| v0.45 までのカードの動きが変わらない | 固定した v0.45（`c7c91ac`）との比較 | tools/engine_lockstep.py と作業用の道具（[continuous-powers-v0.46.md](continuous-powers-v0.46.md) 9.2 節） |

### 原典未確認・未解決

- 新しい停止コードは CP1・CP2 の 2 件（上の「裁定が未解決」の表）。停止コード 55 → 57 件、未解決の裁定 56 → 58 件。
- 既存の問いの再利用: こんらんの 20 の `UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`（こんらん状態のわるいオコリザルのワザは使えない）、せいちょうの 0 枚の HC7、かくさんソーラービームの
  相手の控え 1 匹の FC1、あばれくるう・はなびらのうずの Z23。
- エンジンの未対応で止める場面はありません。
- 実装上の判断（原典で確かめた規定ではない）: 半分の丸めをダメージカウンターの単位にしたこと、同じ段階の効果を集めた順番（順番で結果が変われば決定で選ばせる）、
  ［にげるサポート］で少なくするかを「にげる」のプレイヤーがトラッシュする数で決めること、せいちょうで選ぶプレイヤー。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 11 件。違い 5 件は処理に影響しない。わるいオコリザルのワザの名前の違いは
  kyuura への報告事項）。特殊エネルギーの扱いは、写しに特殊エネルギーがないので確かめていません。

## v0.47 で加えたもの（なにかの化石・ピッピ人形と化石のポケモン・見えない情報を扱う 4 枚・トレーナーの使用を禁止する 2 枚）

依頼の 13 枚（なにかの化石 PMCG3-046・ピッピ人形 PMCG1-091・オムナイト PMCG3-015・オムスター PMCG3-021・カブト PMCG3-035・カブトプス PMCG3-040・プテラ PMCG3-041・
マンキー PMCG2-028・コラッタ（ロケット団）PMCG4-045・スリーパー PMCG3-032・マチスのイーブイ PMCG5-062・マチスのサンダース PMCG5-042・コダック（化石の秘密）PMCG3-010）を、
kyuura データの採用で、どのワザも、どの特殊能力も、どのトレーナーの効果も登録して対応にしました（対応ポケモン 303 → 314。トレーナーの登録 12 → 14・ワザの登録 521 → 538・
特殊能力の登録 39 → 44）。印刷の分類と場での役割を分けるカードの定義（`GameState.card_def`・`printed_def`・`in_play_def`）、カウントされないきぜつ、場からすてる操作
（`DiscardFromPlay`）、プレイヤーに渡す観測（`observe`・`visible_log`）と裏向きのカードを位置で選ぶ決定、プレイヤーに与える期限のあるトレーナーの使用の禁止
（`GameState.trainer_locks`・書き出しの形式 12）を加えました。カードごとの結果・共通の処理・規定と根拠・PF1・PF2・PF3・KA1・互換性・検証は
[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_fossil_hidden_info_v0_47.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 13 枚の 17 のワザ・5 つの特殊能力・2 つのトレーナーの効果の登録（型と値）・文面の確かめ・特殊能力の登録を除くと未対応・進化元（名前の完全一致）・採用の記録と外部照合 | kyuura データの採用・pcg-search.com | `CardDataTest` |
| なにかの化石・ピッピ人形: 場の外ではトレーナーカード・場にいるあいだだけ場での役割（HP 10・タイプなし・ワザなし）・ベンチに出す（空きがなければ手札から出す前に拒否）・トラッシュしない・カウントされないきぜつ（ワザ・ポケモンチェック）・進化したあとはカウントされる・場からすてる（ベンチ・バトル場・控えがいなければ負け・拒否・禁止とガスで止まらない）・なにかの化石への進化と受け継ぎ・その番の制限・突風・ポケモン交換おじさん | 印刷の文面・GR-2000-P307-CARD-OVER-RULE・p.310・p.311・p.313 の記録 | `PlayAsPokemonTest` |
| PF1（対戦準備の停止・最初のポケモンとして出す操作）・PF2（「にげる」とポケモンいれかえ）・PF3（育て屋さんの組と隣） | 3 章 | `PlayAsPokemonTest` |
| ［げんしのちから］（どの入口も `EVOLUTION_PREVENTED`・つきのちから・［うか］・育て屋さん・相手のポケモン・特殊状態とガスで消える・進化しているポケモン・別のプテラ） | 印刷の文面 | `PreventEvolutionTest` |
| ［おみとおし］と観測（相手の手札が全員に見える・特殊状態・ガス・進化・場をはなれた時点から見えない・山札とサイドは枚数だけ・対戦準備の裏向き・すべてのログのイベントの見える範囲） | 印刷の文面 | `RevealHandTest` |
| ［カブトアーマー］（8 段階で切りすて・特殊状態・特殊能力のダメージ・こんらんの 20・KA1 と隣） | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | `KabutoArmorTest` |
| ［スパイ］・［わるふざけ］（見る場所・カードが動かない・見たプレイヤーだけ・特殊状態とガス・自分の番に 1 回・PW3） | 印刷の文面・v0.43 | `PeekAndSwapTest` |
| みらいよち・おどろかす（持ち主・枚数・並べかえ・1 枚と山札 0 枚・GS1・見て山札にもどさせて切る・FC1） | 印刷の文面・v0.39・v0.44 | `ProphecyAndSurpriseTest` |
| 期限のあるトレーナーの使用の禁止（相手プレイヤーに次の相手の番の終わりまで・入れ替えで消えない・［アレルギーかふん］との併存・こうしゅうはは「おもて」だけ・いかりのサンダー・形式 12・まねたずつう） | 印刷の文面・v0.46 | `TrainerLockTest` |
| 正式な開始からの対戦で、13 枚が場に出て使われ、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.47` |
| v0.46 までのカードの動きが変わらない | 固定した v0.46（`30e856e`）との比較 | tools/engine_lockstep.py と作業用の道具（[fossil-hidden-info-v0.47.md](fossil-hidden-info-v0.47.md) 9.2 節） |

### 原典未確認・未解決

- 新しい停止コードは PF1・PF2・PF3・KA1 の 4 件（上の「裁定が未解決」の表）。停止コード 57 → 61 件、未解決の裁定 58 → 62 件。
- 既存の問いの再利用: ［スパイ］・［わるふざけ］の PW3、みらいよちの GS1、おどろかすの FC1、オムスターのみずでっぽうの HC4。
- エンジンの未対応で止める場面はありません。
- 実装上の判断（原典で確かめた規定ではない）: 場での役割のタイプ（色）を「なし」として、「同じ色」の控えはいないとしたこと、［スパイ］・おどろかすの手札を使ったプレイヤーが
  位置で選ぶこと（「無作為に」と書かれていない）、みらいよちの決める順番、［おみとおし］の公開は観測だけでログの記録は本人だけのままにしたこと、場からすてたあとの続き。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 13 件。違い 3 件は書き方の違いで処理に影響しない）。なにかの化石・ピッピ人形の
  場での HP・弱点・抵抗力は pcg-search.com の同じ版のページの値です（kyuura のトレーナーのデータに欄がない。kyuura への報告事項）。

## v0.48 で加えたもの（場のポケモンの今有効な最大HP・タイプ・弱点・抵抗力と、それを変える 7 枚）

依頼の 7 枚（ポリゴン（第1弾）PMCG1-064・ポリゴン（ロケット団）PMCG4-050・モルフォン PMCG2-015・ナツメのゴース PMCG6-049・ナツメのゴースト PMCG6-050・
ナツメのゲンガー PMCG6-054・キョウのメタモン PMCG6-072）を、kyuura データの採用で、どのワザも、どの特殊能力も登録して対応にしました（対応ポケモン 314 → 321。
ワザの登録 538 → 549・特殊能力の登録 44 → 46）。場のポケモンの今有効な最大HP・タイプ（色）・弱点・抵抗力を一か所で求める問い合わせ（`effects.max_hp`・`weakness_of`・
`resistance_of`・`type_readings`・`definition_views`）、期限のない持続する効果（`WeaknessChange`・`ResistanceChange`・`MaxHpSet`）、［へんしょく］の記録
（`PokemonInPlay.type_shift`・書き出しの形式 13）、最大HPの低下の確かめ（`max_hp_drops`）を加えました。カードごとの結果・共通の処理・点検した処理・規定と根拠・VS1・PG1・
MH1・互換性・検証は [effective-pokemon-properties-v0.48.md](effective-pokemon-properties-v0.48.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_effective_pokemon_properties_v0_48.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 7 枚の 11 のワザ・2 つの特殊能力の登録（型と値）・文面の確かめ・新しい型が解決の基盤の要素の並び・採用の記録と外部照合 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| テクスチャー1・2（色だけを変える・番の終わりで消えない・ダメージの計算で使う・置きかえ・ベンチにもどると消える・PG1・まねるワザ）とサイケこうせん | 印刷の文面・GR-2000-P321-DAMAGE-ORDER・GR-2000-P322-PERSISTENT-EFFECTS | `ConversionTest` |
| ［へんしょく］（選べる色・決定の持ち主・不正な答え・自分の番に 1 回・特殊状態とガス・使った番の色・VS1 と読み方・ベンチにもどったあと・形式 13）とりんぷん | 印刷の文面・v0.42 | `ShiftColorTest` |
| ［ガスのからだ］（枚数・ねむり・ガス・きぜつの判定・ワザの効果での低下・ベトベトンへの進化の MH1・ポケモンチェックの HALTED・進化の H1） | 印刷の文面・GR-2000-P323-KNOCKOUT・v0.4a | `GaseousFormTest` |
| ナイトスピリッツ（名前で数える・重なったカードを数えない・先読みの方法の一致） | 印刷の文面・v0.35・v0.39 | `NightSpiritsTest` |
| ダメージぞうふく・やみのこえ（ダメージではない・対象・きぜつ・山札にもどして切る・控えが要らない） | GR-2000-P320-COUNTER-MOVE・v0.40 | `PainAmplifierTest`・`CallOfTheNightTest` |
| きょだいか・はたく（最大HP 80・30 と 10・にげる／ポケモンいれかえ／突風の MH1・置きかえ） | 印刷の文面 | `GiantGrowthTest` |
| 今有効な値を使う既存のワザ（いかりのまえば・ライフダウン・すごむ）・先読みの方法の一致・複製 | — | `EffectiveValueUsersTest` |
| 書き出し（持続する効果の値・形式 13）・観測の値とエンジンの値の一致 | — | `SerializationAndObservationTest` |
| 正式な開始からの対戦で、7 枚のワザ・特殊能力が使われ、ナツメのゴースの系統が 2 進化まで進み、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.48` |
| v0.47 までのカードの動きが変わらない | 固定した v0.47（`556a21a`）との比較 | tools/engine_lockstep.py と作業用の道具（[effective-pokemon-properties-v0.48.md](effective-pokemon-properties-v0.48.md) 10.2 節） |

### 原典未確認・未解決

- 新しい停止コードは VS1・PG1・MH1 の 3 件（上の「裁定が未解決」の表）。停止コード 61 → 64 件、未解決の裁定 62 → 65 件。
- エンジンの未対応で止める場面: ワザの途中の決定を待つあいだにワザの効果で最大HPが下がる場合（`UNSUPPORTED_MAX_HP_DROP_DURING_ATTACK`。今の対応カードでは起こらない）。
- 既存の問いの再利用: 進化の H1・T27（ダメージぞうふく）・HC3・T19b・RD9（やみのこえ）・HC9（まねるワザ）。
- 実装上の判断（原典で確かめた規定ではない）: テクスチャーで選べる色を無色以外の 8 つ（悪・鋼を含む）にしたこと、［へんしょく］の色に無色を含めたこと、もう一度受けた
  テクスチャーを置きかえること、［ガスのからだ］をエネルギーカードの枚数で数えること。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 7 件。違い 1 件はサイトの誤記で処理に影響しない）。

## v0.49 で加えたもの（ワザの出どころ・今の姿を区別する共通の処理と、ナツメのフーディン・メタモン・タケシのキュウコン・思い出させる）

依頼の 4 枚（ナツメのフーディン PMCG6-053・メタモン PMCG3-042・タケシのキュウコン PMCG5-019・トレーナーの思い出させる PMCG5-071）を、kyuura データの採用で、どのワザも、
どの特殊能力も、トレーナーも登録して対応にしました（対応ポケモン 321 → 324。ワザの登録 549 → 551・特殊能力の登録 46 → 49・トレーナーの登録 14 → 15）。場のポケモンの
「実際のカード」「今の姿」（`effects.current_form`。印刷・［へんしん］・「ばける」）・「今使えるワザとその出どころ」（`available_attacks`。今の姿・思い出させる・［サイコリンク］）・
「今持つ特殊能力とその出どころ」（`powers_of`）を区別する問い合わせ、ワザ・特殊能力を印刷したカードの uid で指すコマンドの項目（`UseAttack`・`UsePokemonPower` の `card`）、
のせたカードをもどすコマンド `RemoveDisguise`、思い出させるの記録（`GameState.recalls`）、書き出しの形式 14 を加えました。カードごとの結果・共通の処理・2000年2月の基準と
2000年5月のエラッタの区別・未解決・技術的な制限・実装上の仮定・互換性・検証は [virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_virtual_attacks_transformation_v0_49.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 4 枚の 2 つのワザ・3 つの特殊能力・トレーナーの登録（型と値）・文面の確かめ・採用の記録と外部照合 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| ［サイコリンク］（供給するポケモンの範囲（今有効なタイプ「超」）・処理するポケモン・必要なエネルギー・特殊状態とガス・2 匹の［サイコリンク］・同じワザの 2 つの出どころ・供給するポケモンの進化・VS1） | 印刷の文面・v0.46・v0.48 | `PsylinkTest` |
| メガバーン（使用禁止の効果はワザ（`AttackKey`）で探す。［サイコリンク］で使ったワザの効果の `attack_card`） | 印刷の文面・v0.35・v0.41 | `MegaBurnTest` |
| ［へんしん］（今の姿・エネルギーの支払い・TE1・場所と特殊状態とガス・相手の入れ替えと進化ときぜつ・進化カード・TF1・TF2・メタモンどうし・保存則） | 印刷の文面 | `TransformTest` |
| 「ばける」（のせる・回数・DG3・もどす・特殊状態でもどる・MH1・のせたカードの特殊能力・DG2・DG1・進化の禁止・きぜつ）とおにび | 印刷の文面・kyuura の ERR-BROCK-NINETALES・card_differences の PMCG5-019（2000年2月の基準） | `ShapeshiftTest` |
| 思い出させる（RC1〜RC4・2 進化・ポケモン育て屋さんの重なり・記録と書き出し） | 印刷の文面・GR-2000-P310-EVOLUTION | `RecallTest` |
| まねるワザ・VA1・VS1 | v0.31・v0.35・v0.44・v0.48 | `CopiedAndVirtualAttackTest` |
| 観測・形式 14・コマンドの辞書・先読みの方法の一致 | — | `ObservationAndSerializationTest` |
| 新しく到達する組み合わせ（答えのない決定を残さない・ポケモンいれかえと TF1・「きょだいか」と［ガスのからだ］・突風の答えごとの MH1・こんじょうの写し・でんれい） | — | `ReachableCombinationTest` |
| 正式な開始からの対戦で、4 枚のワザ・特殊能力・トレーナーが使われ、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.49` |
| v0.48 までのカードの動きが変わらない | 固定した v0.48（`7d7f4c5`）との比較 | tools/engine_lockstep.py と作業用の道具（[virtual-attacks-transformation-v0.49.md](virtual-attacks-transformation-v0.49.md) 13.2 節） |

### 原典未確認・未解決

- 新しい停止コードは TE1・TF1・TF2・DG1〜DG3・VA1・RC1〜RC4 の 11 件（上の「裁定が未解決」の表）。停止コード 64 → 75 件、未解決の裁定 65 → 76 件。
- 技術的な制限: 番をまたぐ効果を与えるワザをまねる（`UNSUPPORTED_COPIED_ATTACK`）は v0.35 からのまま。答えのない決定を探す試しは答えの数 256 まで。「最大HPを決まった数にする
  効果と大きくする特殊能力」の組は到達しないので RuntimeError のまま。
- 既存の問いの再利用: MH1（もどす操作・入れ替え）・H1・VS1・PW3（手札に進化カードがない「ばける」）・HC9。
- 実装上の判断（原典で確かめた規定ではない）: 同じワザを 2 匹が供給するときは出どころごとに選べること、のせたあともタケシのキュウコンの「ばける」を持つこと、のせたカードは
  ベンチにもどってものせたままであること、思い出させるで選べるのは記録のポケモン（番号といちばん上のカード）がバトル場にいるときだけであること。
- 「ばける」は 2000.02.14 版の基準（2000年2月）で、のせたカードの特殊能力ははたらき、使えます。kyuura の ERR-BROCK-NINETALES（『トレーナーズ』Vol.6・2000年5月）の
  変更は、この基準のあとの変更なので持ち込んでいません。
- v0.49 で直した既存の不具合: わるいリザードンの「れんぞくファイヤーボール」で HP 以上になったサカキのカイリキーのこんじょうの写しが、エネルギーのトラッシュの決定をまたぐと
  なくなる内部エラー（v0.48 の木でも起こる）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 4 件とも `match`）。

## v0.50 で加えたもの（退化の共通の処理と、ミュウ・退化スプレー）

依頼の 2 枚（ミュウ PMCG3-033・トレーナーの退化スプレー PMCG1-086）を、kyuura データの採用で、どのワザも、トレーナーも登録して対応にしました（対応ポケモン 324 → 325。
ワザの登録 551 → 553・特殊能力の登録 49・トレーナーの登録 15 → 16）。場のポケモンの進化カードをはがす退化の共通の処理（`evolution.devolve`。たいかビーム・退化スプレーで共通）、
退化した番（`PokemonInPlay.devolved_turn`）、トレーナーを使い終えたあとのきぜつの処理（`resolution.after_trainer`。ログ `knock_out` の `timing` は `trainer`）、はがす枚数の決定
（`select_devolve_count`）、書き出しの形式 15 を加えました。カードごとの結果・共通の処理・再利用した記録と導いた処理・未解決・技術的な制限・実装上の仮定・互換性・検証は
[mew-devolution-spray-v0.50.md](mew-devolution-spray-v0.50.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_mew_devolution_v0_50.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 2 枚の 2 つのワザ・トレーナーの登録（型と値）・文面の確かめ・採用の記録と外部照合・研究の対応表の `applied_rule_records` | kyuura の印刷の文面・pcg-search.com・kyuura の記録 4 つ | `CardDataTest`・test_card_sources.py |
| サイコウェーブ（相手についているエネルギーカードの枚数 × 10・0 枚・弱点と抵抗力・［へんしん］） | 印刷の文面・p.321 | `PsywaveTest` |
| たいかビーム（選べるもの・持ち主の手札・相手と自分・選べるものがない・ワザのあとのきぜつ・「とうめい」・「ワザをうけない」・DV5・ゆびをふる・［サイコリンク］・［へんしん］） | 印刷の文面・GR-2000-P324-DEVOLUTION・GR-2000-P323-KNOCKOUT | `DevolutionBeamTest` |
| 退化スプレー（1 枚・何枚も・0 枚・消えるものと残るもの・ポケモン育て屋さんの重なり・DV1・DV4・DV5） | 印刷の文面・GR-2000-P324-DEVOLUTION | `DevolutionSprayTest` |
| トレーナーを使い終えたあとのきぜつ（サイド・バトル場に出す・続き・最後のサイド・控えがいない・MH1） | GR-2000-P323-KNOCKOUT から導いた処理（SUPPORTED） | `AfterTrainerKnockOutTest` |
| 既存の処理との組み合わせ（こうらがえし・かがくへんかガス・アレルギーかふん・げんしのちから・ガスのからだ・思い出させる・1 度だけ使えるワザの記録） | CR-SHELL-ATTACK-ENDS-ON-DEVOLUTION・CR-CHEMICAL-GAS-LEAVES・v0.46〜v0.49 | `DevolutionInteractionTest` |
| 退化した番の進化（DV2。手札・ポケモン育て屋さん・つきのちから・たきのぼりしんか・［うか］・サカキ） | — | `EvolveAfterDevolutionTest` |
| 特殊能力の使用の記録（使ったカードで区別・DV3・形式 14 と 15） | GR-2000-P310-EVOLUTION | `PowerUseAfterDevolutionTest` |
| なにかの化石の重なりの退化（場での役割にもどる・カウントされないきぜつ・DV1） | v0.47 | `FossilDevolutionTest` |
| 状態・書き出し・観測・不変条件、共通の処理の前提 | — | `StateAndSerializationTest`・`CommonDevolveTest` |
| 正式な開始からの対戦で、2 枚のワザ・トレーナーが使われ、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.50` |
| v0.49 までのカードの動きが変わらない | 固定した v0.49（`2f63654`）との比較 | tools/engine_lockstep.py と作業用の道具（[mew-devolution-spray-v0.50.md](mew-devolution-spray-v0.50.md) 10.2 節） |

### 原典未確認・未解決

- 新しい停止コードは DV1〜DV5 の 5 件（上の「裁定が未解決」の表）。停止コード 75 → 80 件、未解決の裁定 76 → 81 件。
- 退化で最大HPがのっているダメージ以下になったポケモンのきぜつは、kyuura の 2000.02.14 版の記録（p.323「16」・p.319・p.324「19」）から導いた処理（SUPPORTED）です。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。退化スプレーで 2 匹以上が同時にきぜつする盤面は今のカードでは起こらず、`after_trainer` は RuntimeError で止めます。
- 実装上の判断（原典で確かめた規定ではない）: 退化スプレーの決定の順番（ポケモン → 枚数）、0 枚を「はがさない」こととして受け付けること、たいかビームで選べるものの並び、
  自分のポケモンにも「とうめい」を評価すること、残ったカードの 1 度だけ使えるワザの記録を残すこと。
- 意図した既存の動作の変更: 「自分の番ごとに1回」の特殊能力の使用の記録を、いちばん上のカードが進化・退化で変わるときに使ったカードで区別するようにしました（v0.49 までは、
  進化したカードの同じ位置の特殊能力を止めていた）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 2 件とも `match`）。

## v0.51 で加えたもの（トラッシュのたねポケモンを持ち主のベンチに出す共通の処理と、ナツメのスリーパー・元気のかけら・ポケモンの笛）

依頼の 3 枚（ナツメのスリーパー PMCG6-051・トレーナーの元気のかけら PMCG1-078・ポケモンの笛 PMCG1-084）を、kyuura データの採用で、どのワザも、トレーナーも登録して対応にしました
（対応ポケモン 325 → 326。ワザの登録 553 → 555・特殊能力の登録 49・トレーナーの登録 16 → 18）。トラッシュのたねポケモンのカードを同じ uid・同じ持ち主のまま持ち主のベンチに出す
共通の処理（`zones.bench_from_discard`。新しい場のポケモンの番号・場に出た番は今の番。前に場にいたときのものは引き継がない）、決定 `bench_from_discard`、ログ
`bench_from_discard`・`bench_from_discard_declined`・`bench_from_discard_none`（公開）を加えました。状態の項目・書き出しの形式（15）は変えていません。カードごとの結果・
共通の処理・再利用した記録・未解決・技術的な制限・実装上の仮定・互換性・検証は [discard-to-bench-v0.51.md](discard-to-bench-v0.51.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_discard_to_bench_v0_51.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 3 枚の 2 つのワザ・2 つのトレーナーの登録（型と値）・文面の確かめ・採用の記録と外部照合・研究の対応表の `applied_rule_records` | kyuura の印刷の文面・pcg-search.com・kyuura の記録 3 つ | `CardDataTest`・test_card_sources.py |
| 共通の処理（同じ uid・持ち主のベンチ・新しい番号・場に出た番・引き継がないもの・確認の漏れの `RuntimeError`・候補・HP の半分・場に出たときの特殊能力・すべてのたねポケモンの最大HP） | GR-2000-P319-HP-AND-DAMAGE・v0.36 の RD2・v0.43・v0.47・v0.48 | `CommonProcessingTest` |
| よみがえらせる（両方のトラッシュ・持ち主のベンチ・ベンチの空きは持ち主の側・出せるカードがない・不正な答え・「ワザをうけない」「とうめい」の評価・先読み・ゆびをふる・［サイコリンク］・［へんしん］） | 印刷の文面・GR-2000-P309-ATTACK-PROCEDURE・GR-2000-P320-COUNTER-MOVE | `InvigorateTest` |
| ふりこののろい（コインの枚数・0 個・控えのカウンター・ディフェンダー・「ダメージを受けない」相手・11 枚の先読み・ゆびをふる） | 印刷の文面・p.321・v0.4b・v0.35 | `PendulumCurseTest` |
| 元気のかけら（自分のトラッシュだけ・カウンターをのせた状態で出す・0 枚・RV1・トレーナーの使用の禁止が先・進化の制限とサカキの許可・きぜつしたポケモン） | 印刷の文面・v0.4a・v0.44・v0.46・v0.47 | `ReviveTest` |
| ポケモンの笛（選ぶのは使ったプレイヤー・相手のベンチ・カウンターなし・0 枚・FT1・相手の次の番の進化） | 印刷の文面 | `PokemonFluteTest` |
| 書き出し・観測 | — | `StateAndObservationTest` |
| 正式な開始からの対戦で、3 枚のワザ・トレーナーと、出したポケモンのそのあとの行動が起こり、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.51` |
| v0.50 までのカードの動きが変わらない | 固定した v0.50（`218eac7`）との比較 | tools/engine_lockstep.py と作業用の道具（[discard-to-bench-v0.51.md](discard-to-bench-v0.51.md) 10.2 節） |

### 原典未確認・未解決

- 新しい停止コードは RV1・FT1 の 2 件（上の「裁定が未解決」の表）。停止コード 80 → 82 件、未解決の裁定 81 → 83 件。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。「場に出た時」の特殊能力を持つたねポケモンは今の写しになく、トラッシュから出す経路の使う機会は決めていません
  （来たら `RuntimeError`）。
- 実装上の判断（原典で確かめた規定ではない）: 持ち主のベンチに空きのないカードは選べるものに入らないこと（RB3）、元気のかけらの「トラッシュ」「ベンチ」は使ったプレイヤーのもの
  （RB10）、選べるものの並び、出したポケモンをベンチの最後に置くこと、よみがえらせるの自分のポケモンにも「とうめい」を評価すること。
- 元気のかけら（出す前の HP）とよみがえらせる（出したあとの今有効な最大HP）の順番の違いは、今の対応カードでは結果を変えません（すべてのたねポケモンで確かめた）。
- カードデータは kyuura の採用で、ガイドブックとは照合していません（pcg-search.com の照合は 2 件 `match`、ナツメのスリーパーは表記だけの `differences`）。

## v0.52 で加えたもの（場のポケモンを場から手札・山札にもどす共通の処理と、フジろうじん・ポケモン回収・エリカのハクリュー）

依頼の 3 枚（トレーナーのフジろうじん PMCG3-048・ポケモン回収 PMCG1-092、エリカのハクリュー PMCG5-066）を、kyuura データの採用で、どのワザも、トレーナーも登録して対応にしました
（対応ポケモン 326 → 327。ワザの登録 555 → 557・特殊能力の登録 49・トレーナーの登録 18 → 20）。場のポケモンが場から手札・山札にもどるとき、どのカードも同じ uid・同じ持ち主の
まま動かす処理（`zones.return_in_play_to_deck` のトレーナーの出どころ・新しい `zones.return_basic_to_hand`）、自分のバトル場のポケモンを場からはなれさせうるトレーナーのあとの
勝ち負けの判定・バトル場に出す決定（`TrainerEffect.empties_active`・`resolution.after_trainer`）、ログ `return_basic_to_hand`（公開）を加えました。状態の項目・書き出しの形式（15）・
決定の種類は変えていません。カードごとの結果・行き先・場をはなれたあとの進行・再利用した記録・未解決・実装上の仮定・互換性・検証は [field-return-v0.52.md](field-return-v0.52.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_field_return_v0_52.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 3 枚の 2 つのワザ・2 つのトレーナーの登録（型と値）・ふぶきの書き方・採用の記録と外部照合・研究の対応表の `applied_rule_records` | kyuura の印刷の文面・pcg-search.com・kyuura の記録 2 つ | `RegistrationTest`・test_card_sources.py |
| フジろうじん（重なったカード・エネルギー・トレーナーを山札へ・切る・きぜつでない・「ばける」のカードと化石の上の進化カード・FJ1・トレーナーの使用の禁止） | 印刷の文面・GR-2000-P322-PERSISTENT-EFFECTS・GR-2000-P312-FIELD・v0.36 | `MrFujiTest` |
| ポケモン回収（ベンチ・バトル場と控えから出す決定・同じ番の続き・持続する効果・新しいポケモンとして出し直す・育て屋さんの重なり・化石・「ばける」・［へんしん］・SU1・SU2・かがくへんかガス・［げんしのちから］・［アレルギーかふん］・［サイコリンク］・MH1・どの答えも止まる場合） | 印刷の文面・v0.42・v0.46〜v0.50 | `ScoopUpTest` |
| ふぶき（「おもて」「うら」・両方に控えがいない・片方だけ・控えのきぜつ） | 印刷の文面・v0.38 | `BlizzardTest` |
| つれさる（両方がもどる・控えのない側の負け・サドンデス・バリアー・「とうめい」・ゆびをふる・［へんしん］・「ばける」・化石・思い出させるの記録・観測） | 印刷の文面・v0.9・v0.31・v0.36・v0.40・v0.49 | `TakeAwayTest` |
| 正式な開始からの対戦で、3 枚のワザ・トレーナーと、もどしたカードのそのあとの行動が起こり、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `tools/existing_effect_games.py --batch v0.52` |
| v0.51 までのカードの動きが変わらない | 固定した v0.51（`674aff0`）との比較 | tools/engine_lockstep.py と作業用の道具（[field-return-v0.52.md](field-return-v0.52.md) 9 章） |

### 原典未確認・未解決

- 新しい停止コードは FJ1・SU1・SU2 の 3 件（上の「裁定が未解決」の表）。停止コード 82 → 85 件、未解決の裁定 83 → 86 件。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。
- 実装上の判断（原典で確かめた規定ではない）: 「ばける」でのせたカードをポケモン回収で進化カードとしてトラッシュすること、つれさるの処理の順番（自分 → 相手。受けなかった側の山札は
  切らない）、フジろうじんでもどしたカードを山札の一番下に置くこと（そのあと切る）。

## v0.53 で加えたもの（山札・トラッシュからカードを選ぶトレーナー 10 枚）

依頼の 10 枚（エネルギー転送 PMCG3-044・モンスターボール PMCG2-048・ボスのやりかた PMCG4-060・タケシの育て方 PMCG5-077・カスミのなみだ PMCG5-069・エリカのお付き PMCG5-072・
メンテナンス PMCG1-085・ダウジングマシーン PMCG1-087・リサイクル PMCG3-047・夜の廃品回収 PMCG4-057）を、kyuura データの採用で登録して対応にしました（トレーナーの登録 20 → 30。
対応ポケモン 327・ワザの登録 557・特殊能力の登録 49 は変わらない）。共通の処理は、選べるカードの種類 `effects.CardFilter`・山札をさがすトレーナー `SearchDeckTrainer`・トラッシュから
選ぶトレーナー `TakeFromDiscardTrainer`・メンテナンスの `ReturnHandToDeckThenDraw` で、新しいゾーンの関数 `zones.return_discard_to_deck`（ログ `discard_to_deck`）、トレーナーの
出どころ（`trainer_card`）を `zones.return_hand_cards_to_deck`・`put_discard_on_deck_top` に加えました。新しい決定の種類は `discard_to_deck`、新しいログのイベントは
`retrieve_trainer`・`discard_to_deck`・`trainer_take_none`。状態の項目・書き出しの形式（15）・公開の API の呼び方は変えていません。カードごとの結果・条件・選べるもの・見せるか・
順番・未解決・実装上の読み方・互換性・検証は [search-retrieval-trainers-v0.53.md](search-retrieval-trainers-v0.53.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_search_retrieval_v0_53.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 10 枚の登録（型と値）・文面と登録の値の照らし合わせ・夜の廃品回収の種類・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| 選べるカードの種類（印刷の定義・なにかの化石・名前の始まり・「水」エネルギーカード） | 印刷の文面・v0.47 | `CardFilterTest` |
| 山札をさがす 6 枚（ちょうど 1 枚・0〜2 枚・見せる／見せない・コインの「うら」で何もしない・選ばない・選べるカードがない・使うための条件・もどしたカードを選べる・ST1・トレーナーの使用の禁止の順番） | 印刷の文面・v0.22・v0.24・v0.44 | `EnergySearchTest`・`PokeBallTest`・`NamedSearchTest`・`MistysTearsTest`・`ErikasMaidsTest` |
| メンテナンス（もどす → 切る → 引く・見せない・FC1） | 印刷の文面・v0.44 | `MaintenanceTest` |
| トラッシュから選ぶ 3 枚（すてたカードを選べる・使っているカードを選べない・相手のトラッシュを選べない・山札の一番上・切らない・最大 3 枚・重複・NG1・ST1） | 印刷の文面 | `ItemFinderTest`・`RecycleTest`・`NightlyGarbageRunTest` |
| 不正な答えで状態が変わらずすんだ条件を取り消さない・カードの保存・渡した状態を変えない・複製・書き出し・観測・トレーナー 1 回ぶんのイベントの並び | — | 各テスト・`CommonTest` |
| 正式な開始からの対戦で、10 枚のどれも使われ、選んだカードがそのあと使われ、監査（不変条件・ログ・書き出し・観測）がすべて通る | — | `GameTest`（`tools/existing_effect_games.py --batch v0.53`） |
| v0.52 までのカードの動きが変わらない | 固定した v0.52（`adc5448`）との比較 | tools/engine_lockstep.py と作業用の道具（[search-retrieval-trainers-v0.53.md](search-retrieval-trainers-v0.53.md) 9 章） |

### 原典未確認・未解決

- 新しい停止コードは ST1・NG1 の 2 件（上の「裁定が未解決」の表）。停止コード 85 → 87 件、未解決の裁定 86 → 88 件。メンテナンスの手札が足りない場面は v0.44 の FC1。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。
- 実装上の判断（原典で確かめた規定ではない）: ダウジングマシーンの「すてることによって」を使うための条件と読む（DM1）・すてたトレーナーカードを選べる（DM2）・自分のトラッシュ（DM3）、
  モンスターボールの「うら」では切らない（MB1）、選ばない・選べるカードがないときも山札を切る（SR1）、山札にもどす位置は一番下（PT7）、夜の廃品回収の kyuura の種類
  `rockets_secret_machine` は処理に影響しない（RS1）。

## v0.54 で加えたもの（手札の入れ替え・ドロー・情報の確認のトレーナー 10 枚）

依頼の 10 枚（にせオーキドはかせ PMCG1-089・にせオーキドの逆襲 PMCG4-059・ギャンブラー PMCG3-045・ナツメの眼 PMCG6-078・カツラの奥の手 PMCG6-081・エリカ PMCG5-083・
スパイ作戦 PMCG5-088・カツラのギャンブル PMCG6-076・ミニスカート PMCG1-095・ポケモン図鑑 HANDY505 PMCG1-082）を、kyuura データの採用で登録して対応にしました（トレーナーの登録
30 → 40。対応ポケモン 327・ワザの登録 557・特殊能力の登録 49 は変わらない）。共通の処理は `effects.ReturnHandsToDeckTrainer`（5 枚）・`DrawIfOnlyNamedInHand`・`EachPlayerMayDraw`・
`DiscardFromHandThenDrawTrainer`（2 枚）・`ArrangeOwnDeckTopTrainer` で、新しいゾーンの関数 `zones.reveal_hand`・`return_revealed_hand_cards_to_deck`・`look_at_hand`、新しい決定の
種類 `select_draw_count`、新しいログのイベント `reveal_hand`・`revealed_hand_to_deck`・`look_at_hand`・`trainer_draw_declined`・`trainer_discard_declined`・
`look_at_deck_top_declined`、新しい拒否のコード `OTHER_CARDS_IN_HAND` を加えました。状態の項目・書き出しの形式（15）・公開の API の呼び方は変えていません。カードごとの結果・
条件・順番・枚数・見せるか・未解決・実装上の読み方・互換性・検証は [hand-deck-trainers-v0.54.md](hand-deck-trainers-v0.54.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_hand_deck_trainers_v0_54.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 10 枚の登録（型と値）・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表・観測の表 | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| 手札を山札にもどす 5 枚（相手の手札 0 枚・山札が足りない・使うための条件・コインの両面・プレイヤーごとのもどした枚数・トレーナーカードだけ（なにかの化石・ピッピ人形を含む）・0 枚でも切る・見せ合い） | 印刷の文面・p.312 | `ImposterOakTest`・`ImposterOaksRevengeTest`・`GamblerTest`・`SabrinasGazeTest`・`LassTest` |
| カツラの奥の手（同じ名前はよい・ほかのカードがあれば使えない・手札を見せない） | 印刷の文面 | `BlainesLastResortTest` |
| エリカ（使ったプレイヤー → 相手・相手の決定・0 枚・山札が 0 枚・決定するプレイヤーの不変条件） | 印刷の文面 | `ErikaTest` |
| スパイ作戦・カツラのギャンブル（見え方・相手の手札 0 枚・0 枚・HC5・コイン・山札が足りない） | 印刷の文面・v0.31 の HC5 | `SecretMissionTest`・`BlainesGambleTest` |
| ポケモン図鑑（0〜5 枚・見る前は数だけ・並べかえ・下の並び・切らない・山札 0／1 枚） | 印刷の文面・v0.47 | `PokedexTest` |
| トレーナーの使用の禁止・渡した状態を変えない・カードの保存・決定を待つ間の書き出し・観測・不変条件 | — | `CommonTest` |
| 正式な開始からの対戦で、10 枚のどれも使われ、監査（不変条件・ログ・書き出し・受け付けた操作ごとの観測）がすべて通る | — | `GameTest`（`tools/existing_effect_games.py --batch v0.54`） |
| v0.53 までのカードの動きが変わらない | 固定した v0.53（`a48b49b`）との比較 | tools/engine_lockstep.py と作業用の道具（[hand-deck-trainers-v0.54.md](hand-deck-trainers-v0.54.md) 9 章） |

### 原典未確認・未解決

- 新しい停止コード・未解決の裁定はありません（停止コード 87 件・未解決の裁定 88 件のまま）。カツラのギャンブルの 0 枚は v0.31 の HC5（上の「裁定が未解決」の表）。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。
- 実装上の判断（原典で確かめた規定ではない）: 両方のプレイヤーの処理は使ったプレイヤー → 相手の順（HD1）、もどすカードが 0 枚でも山札を切る（HD2）、もどす位置は一番下（HD3）、
  スパイ作戦のトラッシュと引くことは 1 つの「のぞむなら」（SM1）・相手の手札 0 枚でも見る処理をして続ける（SM2）・見るのは 1 回で公開し続けない（SM3）、エリカの相手の枚数は
  相手が決める（ER1）、ポケモン図鑑の 0 枚は見ないこと（PD1）、ミニスカートのトレーナーカードは手札にある間の印刷の分類で種類で除かない（LS1）。

## v0.55 で加えたもの（すぐに使い終わるトレーナー 16 枚）

依頼の 16 枚（カスミのいかり PMCG5-075・ロケット団のおねーさん PMCG4-061・礼儀作法 PMCG5-082・トラッシュ交換 PMCG6-077・エネルギー・リムーブ PMCG1-070・超エネルギーリムーブ
PMCG1-088・いいきずぐすり PMCG1-075・なんでもなおし PMCG1-080・ポケモンセンター PMCG1-083・ねむれ!ねむれ! PMCG4-054・エネルギーサーキュレート PMCG5-067・エリカの親切 PMCG5-084・
タケシ PMCG5-089・サカキの切り札 PMCG6-096・ナツメ PMCG6-098・ワープポイント PMCG6-080）を、kyuura データの採用で登録して対応にしました（トレーナーの登録 40 → 56。対応ポケモン
327・ワザの登録 557・特殊能力の登録 49 は変わらない）。共通の処理は `effects.DiscardAttachedEnergyTrainer`（2 枚）・`HealEachDamagedPokemonTrainer`（3 枚）と、v0.53 の
`SearchDeckTrainer`（礼儀作法。項目 `no_basic_in_hand`・`reveal_hand` と `CardFilter("basic_pokemon")` を加えた）で、ほかは 1 枚ずつの型です。新しいゾーンの関数 7 つ（場のエネルギー
カードをトラッシュ・手札・別のポケモンへ、見たカードを手札とトラッシュへ、相手の手札のカードを相手の山札へ、トラッシュをすべて山札へ、山札の上をトラッシュへ）、新しい決定の種類
`take_looked_cards`・`opponent_hand_to_deck`・`select_counter_count`、新しいログのイベント（[instant-trainers-v0.55.md](instant-trainers-v0.55.md) 2 章）、新しい拒否のコード
`NO_ENERGY_TO_DISCARD`・`BASIC_POKEMON_IN_HAND` を加えました。状態の項目・書き出しの形式（15）・公開の API の呼び方は変えていません。カードごとの結果・条件・対象・順番・枚数・
見せるか・未解決・実装上の読み方・互換性・検証は [instant-trainers-v0.55.md](instant-trainers-v0.55.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_instant_trainers_v0_55.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 16 枚の登録（型と値）・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表・観測の表 | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| 山札・手札・トラッシュ（カスミのいかり・ロケット団のおねーさん・礼儀作法・トラッシュ交換。見え方・0 枚・山札 7 枚・使うための条件・切るか） | 印刷の文面 | `MistysWrathTest`・`RocketsSneakAttackTest`・`GoodMannersTest`・`TrashExchangeTest` |
| 場のエネルギーカード（エネルギー・リムーブ・超エネルギーリムーブ・いいきずぐすり・エネルギーサーキュレート・ナツメ。段階の順番・前の段階を取り消さない・FC1・MH1） | 印刷の文面・v0.44・v0.48 | `EnergyRemovalTest`・`SuperEnergyRemovalTest`・`SuperPotionTest`・`EnergyFlowTest`・`SabrinaTest` |
| ダメージカウンター・特殊状態（ポケモンセンター・エリカの親切・タケシ・サカキの切り札・なんでもなおし・ねむれ!ねむれ!） | 印刷の文面・p.322 | `HealEachTest`・`GiovannisLastResortTest`・`FullHealTest`・`SleepTrainerTest` |
| ワープポイント（相手が先・持ち主が選ぶ・控えなし・SG1） | 印刷の文面・v0.40 | `WarpPointTest` |
| トレーナーの使用の禁止・渡した状態を変えない・カードの保存・使用中のカードの位置・決定の途中の保存と復元・観戦者の見え方・同じカードの 2 枚目 | — | `CommonTest` |
| 正式な開始からの対戦で、なんでもなおしを除く 15 枚が使われ、監査（不変条件・ログ・書き出し・受け付けた操作ごとの観測）がすべて通る | — | `GameTest`（`tools/existing_effect_games.py --batch v0.55`） |
| v0.54 までのカードの動きが変わらない | 固定した v0.54（`d86776f`）との比較 | tools/engine_lockstep.py と作業用の道具（[instant-trainers-v0.55.md](instant-trainers-v0.55.md) 9 章） |

### 原典未確認・未解決

- 新しい停止コードは MW1・EM1・SP1・FH1・GL1・GL2・SB1・SB2 の 8 件（停止コード 95 件・未解決の裁定 96 件。上の「裁定が未解決」の表）。FC1・SG1・MH1 は既存の問いのまま。
- 技術的な制限: 新しくエンジンの未対応にしたものはありません。
- 実装上の判断（原典で確かめた規定ではない）: ロケット団のおねーさんでトレーナーカードがなければ切らない（RS1）、ワープポイントの SG1 は使ったプレイヤーに控えがいないときだけ（WP1）、
  エリカの親切は使ったプレイヤー → 相手の順（EK1）、ナツメは 1 回でつけなおす（SA1）、ダメージのあるポケモンがいなければ何も起こらずに使い終わる（HE1）、なんでもなおしは
  どの読み方でも結果が同じ場合だけ回復する（FH2）、もどす位置は山札の一番下（PT7 と同じ）。
- 正式な開始からの対戦では、なんでもなおしを使えた場面がなかった（いつも FH1）。回復は単体テストで確かめた。

## v0.56 で加えたもの（相手の決定・番の終わり・期限のある効果のトレーナー 10 枚）

依頼の 10 枚（エリカの香水 PMCG5-073・マチス PMCG5-092・ロケット団のワナ PMCG5-096・ロケット団員 PMCG6-089・マチスの交渉 PMCG5-081・カスミのわがまま PMCG5-086・カスミ PMCG5-085・
キョウ PMCG6-094・見えない壁 PMCG6-079・ロケット団の実験 PMCG6-091）を、kyuura データの採用で登録して対応にしました（トレーナーの登録 56 → 66。対応ポケモン 327・ワザの登録 557・
特殊能力の登録 49 は変わらない）。共通の進行は 10 枚に要るものだけです: 相手プレイヤーに答えさせる決定（`accept_request`）、手札のたねポケモンを相手のベンチ・自分のバトル場に出す
（`zones.hand_to_bench_by_effect`・`hand_basic_to_active`。場に出たときの特殊能力を持つたねポケモンは写しにないので `effects.placed_entry_power_guard` で止める）、使用中のカードを
トラッシュしてから番を終える（`TrainerEffect.may_end_turn`・`resolution.end_turn_after_trainer`）、きぜつによらずサイドを取って使い終えてから勝ち負けを判定する
（`TrainerEffect.takes_prizes`・`resolution.after_trainer`）、期限のある効果（プレイヤーの記録 `GameState.trainer_effects`。カスミの + 20（p.321 の 6 段階）・キョウのどく・見えない壁の
控えへのワザのダメージの無効。どれもダメージの時点の場で決める）と、ロケット団の実験の自分へのトレーナーの使用の禁止（v0.47 の `TrainerUseLock` の `origin="trainer"`。消える番は
使った番 + 2）。書き出しの形式 16（最上位の `trainer_effects`・禁止の `origin`）。新しい決定の種類 `accept_request`・`opponent_hand_to_bench`・`select_hand_positions`・
`hand_to_active`・`swap_with_prize`、新しいログのイベント（[trainer-decisions-turn-effects-v0.56.md](trainer-decisions-turn-effects-v0.56.md) 9 章）。公開の API の呼び方は変えて
いません。カードごとの結果・進行・順番・未解決・互換性・検証は [trainer-decisions-turn-effects-v0.56.md](trainer-decisions-turn-effects-v0.56.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_trainer_decisions_turn_effects_v0_56.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 10 枚の登録（型と値）・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表・観測の表・場に出たときの特殊能力の確かめ | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| 相手の手札・相手のベンチ・自分のバトル場（エリカの香水・マチス・ロケット団のワナ。見え方・位置で選ぶ・0 枚・条件・LS1・RT1） | 印刷の文面 | `ErikasPerfumeTest`・`LtSurgeTest`・`RocketsTrapTest` |
| 番の終わり・相手の答え・サイド（ロケット団員・マチスの交渉・カスミのわがまま。RG1・MY1・使い終えてからの勝ち負けの判定・サドンデス） | 印刷の文面・p.311・p.312 | `RocketGruntTest`・`LtSurgesTreatyTest`・`MistysWishTest` |
| 期限のある効果（カスミの 6 段階・今の姿・2 枚・MS1、キョウのどく・ダメージなし・控え・二重にしない・KG1、見えない壁の期限・かがくへんかガス・自分のワザ・コインの前の停止） | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | `MistyTest`・`KogaTest`・`InvisibleWallTest` |
| ロケット団の実験の自分への禁止（期限・重なる禁止）・ST1 | 印刷の文面・v0.47・v0.53 | `RocketsExperimentTest` |
| 書き出し（形式 16・形式 1〜15 の拒否）・決定の途中の保存と復元・使用者・相手・観戦者の観測・渡した状態を変えない・カードの保存・トレーナーの使用の禁止が先 | — | `SaveObservationTest` |
| 正式な開始からの対戦で 10 枚とも使われ、なんでもなおしが回復し、監査（不変条件・ログ・書き出し・受け付けた操作ごとの観測）がすべて通る | — | `GameTest`（`tools/existing_effect_games.py --batch v0.56` の 2 seed） |
| v0.55 までのカードの動きが変わらない | 固定した v0.55（`352c0a2`）との比較 | tools/engine_lockstep.py と作業用の道具（[trainer-decisions-turn-effects-v0.56.md](trainer-decisions-turn-effects-v0.56.md) 12 章） |

### 原典未確認・未解決

- 新しい停止コードは LS1・RT1・RG1・MY1・MS1・KG1 の 6 件（停止コード 101 件・未解決の裁定 102 件。上の「裁定が未解決」の表）。ST1・G37・MH1・v0.4b の
  `UNRESOLVED_PREVENTED_COIN_DAMAGE` は既存の問いのまま。
- 技術的な制限: 場に出たときに使える特殊能力を持つたねポケモンを、エリカの香水・マチスで場に出す場面（写しにないので起こらない。来たら `RuntimeError`）。
- 実装上の判断（原典で確かめた規定ではない）: マチスの交渉は使ったプレイヤー → 相手の順に取る、エリカの香水は手札の並びの順に出す、ロケット団のワナでもどす位置は山札の一番下、
  「てよい」の 0 枚は出さないこと。
- v0.55 の持ち越し: なんでもなおしの回復を正式な対戦で示した（v0.56 の検証用デッキで 12 回使い 12 回回復）。tools/existing_effect_games.py の `run` が同じ局の重複を除き、予定と
  行った局数の両方を出す（v0.55 の「40 局」は重複を含み、異なる局は 30）。

## v0.57 で加えたもの（スタジアム 14 枚と共通の処理）

依頼の 14 枚（ニビシティジム PMCG5-079・ハナダシティジム PMCG5-080・抵抗力低下ジム PMCG5-091・ロケット団の特訓ジム PMCG5-095・グレンタウンジム PMCG6-085・タマムシシティジム PMCG5-078・
セキチクシティジム PMCG6-086・ヤマブキシティジム PMCG6-090・せまいジム PMCG5-070・ロケット団の爆発ジム PMCG6-092・トキワシティジム PMCG6-097・クチバシティジム PMCG5-076・
リムーブ禁止ジム PMCG5-094・錯乱ジム PMCG5-087）を、kyuura データの採用で登録して対応にしました（トレーナーの登録 66 → 80。対応ポケモン 327・ワザの登録 557・特殊能力の登録 49 は
変わらない）。共通の処理は 14 枚に要るものだけです: 場のスタジアム（`GameState.stadium`。効果は問い合わせのたびに場のカードの実装から求める。新しいスタジアムが場に出たら古いものを
持ち主のトラッシュに。2003 年の「1 番に 1 枚」は使わない）、自分の番に使う効果（コマンド `UseStadium`・再開先 `"stadium"`・記録 `stadium_uses_this_turn`・`resolution.after_stadium`）、
ダメージの段階（ニビの抵抗力・グレンの弱点を計算しない、抵抗力低下ジムの抵抗力の数、クチバの 6 段階の + 10）、にげるの数の決まった増減（CP2 は既存の問い）、ベンチの数の上限
（`stadiums.bench_limit`）、ベンチに出す時（爆発ジム）・進化させる時（トキワ）・ワザを使う時（クチバ）・トレーナーを使う時（リムーブ禁止ジム・錯乱ジム）の反応、錯乱ジムで相手
プレイヤーが借りて使う（`TrainerInUse.user`）。書き出しの形式 17（最上位の `stadium`・`stadium_uses_this_turn`、`trainer_in_use.user`）。新しい決定の種類 `stadium_return_bench`・
`evolution_heal`、新しいログのイベント（[stadiums-v0.57.md](stadiums-v0.57.md) 8 章）。公開の API のほかの呼び方は変えていません（`UseAttack` に `stadium_coin` を加えた）。
カードごとの結果・共通の処理・未解決・互換性・検証は [stadiums-v0.57.md](stadiums-v0.57.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_stadiums_v0_57.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 14 枚の登録（型と値）・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| 場に出す・入れかえ・持ち主のトラッシュ・トレーナーの使用の禁止・錯乱ジムのコインを投げない | rule_differences の stadium の 2000.02.14 版の行・GR-2000-P312-FIELD・印刷の文面 | `PlacementTest` |
| ダメージの段階（ニビ・グレン・抵抗力低下ジム）・にげるの数（ハナダ・特訓ジム・CP2）・ベンチの数（せまいジム） | 印刷の文面・p.321 | `ContinuousTest` |
| 自分の番に使う効果（タマムシ・セキチク・ヤマブキ）と TG1・FG1・FG2・STB1 | 印刷の文面 | `ActivatedTest` |
| せまいジムが場に出た時・爆発ジム・トキワシティジムと EX1・VG1 | 印刷の文面 | `ReactionTest` |
| クチバシティジムのコインと VM1 | 印刷の文面・p.309・p.321 | `DeclarationTest` |
| 錯乱ジム（「おもて」・「うら」・借りて使う・使えないカード・CH1）・リムーブ禁止ジム | 印刷の文面・p.310 | `ChaosTest` |
| 正式な開始からの対戦で 14 枚とも場に出て入れかわり、監査（不変条件・ログ・書き出し・受け付けた操作ごとの観測）がすべて通る | — | `tools/existing_effect_games.py --batch v0.57`（[stadiums-v0.57.md](stadiums-v0.57.md) 13 章） |
| v0.56 までのカードの動きが変わらない | 固定した v0.56（`8d24eb2`）との比較 | tools/engine_lockstep.py と作業用の道具（[stadiums-v0.57.md](stadiums-v0.57.md) 13 章） |

### 原典未確認・未解決

- 新しい停止コードは STB1・TG1・FG1・FG2・EX1・VG1・VM1・CH1 の 8 件（停止コード 109 件・未解決の裁定 110 件。上の「裁定が未解決」の表）。CP2・H1・MH1 は既存の問いのまま。
- 技術的な制限: ロケット団の爆発ジムのダメージできぜつする場面（今の写しのたねポケモンの HP は 30 以上で起こらない）、特殊能力で「サカキのポケモン」を山札から進化させる場面
  （写しにない）は `RuntimeError`。v0.13 の約束で書いたワザの実装でクチバシティジムのコインを選ぶのは `UNSUPPORTED_ATTACK`。
- 実装上の判断（原典で確かめた規定ではない）: せまいジムで両方が 5 匹なら番でないプレイヤーが先、ヤマブキシティジムは 1 回の使用で 1 枚、クチバシティジムの「うら」の自分への
  ダメージはダメージの要素の最後（なければ最初の効果の要素の前）、リムーブ禁止ジムの追加の 2 枚は手札から出したあと・カードの効果の前に払う。
- 関連する「○○の」ポケモン（写しにないもの）は加えていない。v0.56 の監査の漏れ（`swap_prize_with_hand` のサイドの組み立て直し）を直した。

## v0.58 で加えたもの（スタジアムの処理を再利用するカード 3 枚と特殊エネルギー 4 枚）

依頼の 7 枚（タケシのゴローン PMCG5-052・タケシのゴローニャ PMCG5-053・ナツメのサイキックコントロール PMCG6-088・無色2個エネルギー PMCG1-096・きずぐすり配合エネルギー PMCG4-063・
なんでもなおし配合エネルギー PMCG4-064・レインボーエネルギー PMCG4-065）を、kyuura データの採用で登録して対応にしました（対応ポケモン 327 → 329・トレーナーの登録 80 → 81・
特殊エネルギーの登録 0 → 4・ワザの登録 557 → 561。特殊能力の登録 49 は変わらない）。共通の処理は、エネルギーのカードの枚数・個数・色の割り当てを分けたこと（`effects.energy_units`・
`attached_units`・`attack_cost_payable`・`cards.can_pay_with_units`。にげるは個数で数える）、効果の登録表の特殊エネルギー（`EffectRegistry` の `energies`。`SpecialEnergyEffect`）、
手札から出してつけたときの効果（`energy_attached_from_hand`・`resolution.after_energy`）、外側のトレーナーの効果で相手のトラッシュのトレーナーを使う処理（`GameState.trainer_stack`・
`TrainerInUse.via`）、ワザの効果で場のスタジアムをトラッシュする要素（`programs.DiscardStadium`）です。書き出しの形式 18（最上位の `trainer_stack`・`trainer_in_use.via`）。新しい
決定の種類 `use_discard_trainer`、新しいログのイベント `energy_heal`・`energy_damage`・`stadium_discard_none`・`discard_trainer_use_none`・`discard_trainer_use_declined`。公開の API の
呼び方は変えていません（`AttachEnergy` で特殊エネルギーもつけられる）。カードごとの結果・共通の処理・未解決・互換性・検証は
[stadium-reuse-special-energy-v0.58.md](stadium-reuse-special-energy-v0.58.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_stadium_reuse_special_energy_v0_58.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 7 枚の登録・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表・特殊エネルギーの 4 枚の制限 | kyuura の印刷の文面・カードの名前と同じ版の記号（無色2個エネルギー）・pcg-search.com・GR-2000-P308-SAME-NAME | `CardDataTest`・test_card_sources.py |
| エネルギーの個数と支払い | 印刷の文面 | `EnergyUnitsTest` |
| にげる（個数で数える・RT1） | 印刷の文面 | `RetreatTest` |
| 手札からつけたときの効果・エナジートランスでの移動・RB2・RB4 | GR-2000-P310-ATTACH-ENERGY・CR-ENERGY-TRANS-RAINBOW・CR-ENERGY-TRANS-NOT-ATTACHMENT | `AttachEffectTest` |
| RB1・TE2・場の外の特殊エネルギー（エネルギー回収）・エネルギー・リムーブ | ERR-ENERGY-RETRIEVAL・印刷の文面 | `RainbowQuestionTest` |
| ばくれつ・いわなだれ | 印刷の文面 | `GravelerGolemTest` |
| サイキックコントロール（コイン・使えるカード・使う・使わない・書き出し・使うための条件・錯乱ジム・リムーブ禁止ジム・トレーナーの使用の禁止・CH1） | 印刷の文面 | `PsychicControlTest`・`PsychicControlTurnTest` |
| 正式な開始からの対戦で監査がすべて通る | — | `GameTest`・`tools/existing_effect_games.py --batch v0.58` |
| v0.57 までのカードの動きが変わらない | 固定した v0.57（`5b32812`）との比較 | tools/engine_lockstep.py と作業用の道具（[stadium-reuse-special-energy-v0.58.md](stadium-reuse-special-energy-v0.58.md) 7 章） |

### 原典未確認・未解決

- 新しい停止コードは RB1・RB2・RB3・RB4・TE2・RT1 の 6 件（停止コード 115 件・未解決の裁定 116 件。上の「裁定が未解決」の表）。
- 技術的な制限: 特殊エネルギーのつけたときの効果と、つけたときにはたらく特殊能力が同じタイミングに起こる組（今の写しでは起こらない。`RuntimeError`）。
- 実装上の読み方（原典で確かめた規定ではない）: エナジーバーンで無色2個エネルギーは「炎」2 個、サイキックコントロールで使うカードは使用中の場所に移って持ち主のトラッシュにもどる、
  外側・内側の使用で錯乱ジムのコインを別々に投げる。

kyuura への報告事項（kyuura のデータ・記録は変えていない）: 無色2個エネルギーの `energy.provides` が空・日本語の説明が null、配合エネルギーの説明の空行、新しい停止コード 6 件。

## v0.59 で加えたもの（特殊能力を止める効果・エネルギーをつける操作を変える効果の 6 枚）

依頼の 6 枚（マルマイン PMCG1-040・カツラ PMCG6-093・タケシの保護 PMCG5-090・カスミのメノクラゲ PMCG5-030・わるいアーボック PMCG4-008・まきちらせ!ベトベトガス PMCG4-056）を、
kyuura データの採用で、どのワザ・特殊能力・トレーナーも登録して対応にしました（対応ポケモン 329 → 332・トレーナーの登録 81 → 84・ワザの登録 561 → 565・特殊能力の登録 49 → 50）。
共通の処理は、特殊能力が止まっているかを一か所で聞くこと（`continuous.power_suppressed`。かがくへんかガスとまきちらせ!ベトベトガス。宣言して使う特殊能力の使用だけを止める
ショックアイは `persistent.powers_use_prevented`）、エネルギーカードをつける経路が共通に聞く禁止（`effects.energy_attach_block`）、相手のワザ・トレーナーではがせないエネルギー
（`effects.energy_removal_protected`）、エネルギーとしてついているポケモンのカード（`GameState.energy_roles`・`EnergyRole`）、1 回の操作で 2 枚をつける `AttachEnergy.energy2` です。
書き出しの形式 19（最上位の `energy_roles`）。新しい拒否のコード `POWER_USE_PREVENTED`・`ENERGY_ATTACH_PREVENTED`・`DOUBLE_ATTACH_NOT_ALLOWED`・`NOT_FIRE_ENERGY`、新しいログの
イベント `energy_conversion`。カードごとの結果・共通の処理・未解決・互換性・検証は [energy-control-power-suppression-v0.59.md](energy-control-power-suppression-v0.59.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_energy_control_power_suppression_v0_59.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 6 枚の登録・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| まきちらせ!ベトベトガス（宣言して使う・常にはたらく特殊能力・かがくへんかガスを止め、期限のあとにもどる・GG1） | 印刷の文面・CR-CHEMICAL-GAS-USE-VS-POWER・CR-CHEMICAL-GAS-ALL-POWERS・CR-POWER-BACK-AFTER-RECOVERY | `GoopGasTest` |
| ショックアイ（ベンチのポケモン・宣言して使う特殊能力だけ）・どくのきり | 印刷の文面・CR-CHEMICAL-GAS-USE-VS-POWER | `ShockEyeTest` |
| クリスタルビーム（「おもて」・「うら」） | 印刷の文面 | `CrystalBeamTest` |
| カツラ（1 回の操作で 2 枚・不正な 2 枚・BL1・この番だけ） | 印刷の文面 | `BlaineTest` |
| タケシの保護（ついたまま・相手のトレーナーではがされない・EM1・TR1） | 印刷の文面 | `BrocksProtectionTest` |
| ［エネエネ］（きぜつ・つける・サイド・支払い・役割の終わり・BZ1〜BZ3・使えない場面） | 印刷の文面 | `BuzzapTest` |
| 組み合わせ（CB1・G37・ふしちょうの機会）・不変条件 | — | `InteractionTest`・`InvariantTest` |
| 正式な開始からの対戦で監査がすべて通る | — | `tools/existing_effect_games.py --batch v0.59` |
| v0.58 までのカードの動きが変わらない | 固定した v0.58（`1392f8c`）との比較 | tools/engine_lockstep.py と作業用の道具（[energy-control-power-suppression-v0.59.md](energy-control-power-suppression-v0.59.md) 7 章） |

### 原典未確認・未解決

- 新しい停止コードは GG1・BL1・CB1・BZ1・BZ2・BZ3・BZ4 の 7 件（停止コード 122 件・未解決の裁定 123 件。上の「裁定が未解決」の表）。
- 宣言の前の先読みは、選ぶ答えのどれかが問いに当たれば宣言の前に止めるので、相手の場にこんじょうを使えるポケモンがいてショックアイで HP 以上になりうるときは、ほかのポケモンを選ぶ
  つもりでもワザを使えない（G37。v0.15c からの先読みの動き）。
- 実装上の判断（原典で確かめた規定ではない）: ［エネエネ］の役割のカードがついていなくなったら印刷のポケモンのカードにもどる、2 枚目のカツラは効果を重ねない。

kyuura への報告事項（kyuura のデータ・記録は変えていない）: まきちらせ!ベトベトガスの pcg-search.com の説明文に「おたがいの場の」がない（処理に影響しない）、GG1 の記録が
card_differences の二次資料だけ、6 枚に最新の説明・照合の記録がない、新しい停止コード 7 件は kyuura の未解決の一覧にない。

## v0.60 で加えたもの（控えへのコイン・ダメージを受けない効果・攻撃するときの特殊能力・相手の効果を受けないダメージの 4 枚）

依頼の 4 枚（サンダー（化石の秘密）PMCG3-026・R団のストライク PMCG5-016・カスミのギャラドス PMCG5-035・タケシのサンドパン PMCG5-050）を、kyuura データの採用で、どのワザ・特殊能力も
登録して対応にしました（対応ポケモン 332 → 336・ワザの登録 565 → 571・特殊能力の登録 50 → 51。トレーナー 84・エネルギー 10 は変わらない。PMCG1〜PMCG6 の未対応は 31 → 27 枚）。
共通の処理は、相手の控えそれぞれにコインを投げる要素（`programs.CoinPerOpponentBench`）、相手のワザのダメージを受ける時のコインでダメージを受けない持続する効果
（`state.TailsDamageGuard`。`kernel.damage_guard_passes`。ダメージを受けたら `persistent.remove_on_damage` で消える。`DamageResult.dodged`）、ワザを使う時に p.309 の手順 4 の効果として
はたらく特殊能力（`effects.FailAndReturnOnAttack`・`attack_rebellion_powers`。`flow._rebellion_failed`。AC13 で手順 4 の効果として数える）、相手の対戦ポケモン自身が持っている効果を
計算しないダメージ（`Damage.defender_effects`。`attack_damage_modifiers` の `exclude`・`first_void` の `held_by_receiver`）です。書き出しの形式は 19 のまま（持続する効果の種類
`tails_damage_guard`・消える理由 `damaged`）。新しいログのイベント `bench_coin_results`・`damage_guard_check`・`rebellion_check`。カードごとの結果・共通の処理・未解決・互換性・検証は
[coins-defense-rebellion-v0.60.md](coins-defense-rebellion-v0.60.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_coins_defense_rebellion_v0_60.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 4 枚の登録・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| サンダーストーム（控えごとのコイン・控えなし・「うら」の数の自分へのダメージ・［はんげき］の時点・同時のきぜつ・TS1・先読みの方法の一致） | 印刷の文面・CR-COUNTERATTACK-TIMING | `ThunderstormTest` |
| かげぶんしん（「うら」で受けない・「おもて」で消える・0 ダメージ・ダメージ以外の効果・どく・入れ替え・使い直し・自分へのダメージ・Z23） | 印刷の文面・GR-2000-P320-COUNTER-MOVE | `ShadowImagesTest` |
| ［はんこう］（山札にもどる・続く・負け・こんらん・AC13・かがくへんかガス・宣言できない・先読みの方法の一致） | 印刷の文面・p.309 の手順 4（v0.36） | `RebellionTest` |
| スピードスター（弱点・ディフェンダー・特殊能力・持続する効果・「とうめい」を計算しない・プラスパワーと［はんげき］）・とげボール | 印刷の文面 | `SpeedStarTest` |
| 組み合わせ（ショックアイ・まきちらせ!ベトベトガス・ゆびをふる・状態の複製） | CR-CHEMICAL-GAS-USE-VS-POWER | `InteractionTest` |
| 正式な開始からの対戦で監査がすべて通る | — | `tools/existing_effect_games.py --batch v0.60` |
| v0.59 までのカードの動きが変わらない | 固定した v0.59（`20a99f1`）との比較 | tools/engine_lockstep.py と作業用の道具（[coins-defense-rebellion-v0.60.md](coins-defense-rebellion-v0.60.md) 8 章） |

### 原典未確認・未解決

- 新しい停止コードは TS1 の 1 件、コードのない問いは SS1（停止コード 123 件・未解決の裁定 125 件。上の「裁定が未解決」の表）。
- 再利用した問い: AC13（［はんこう］とほかの手順 4 の効果）・Z23（かげぶんしんで受けなかったダメージのあとの「ダメージを与えた後」の効果）・T27・VM1・C18。
- 実装上の読み方（原典で確かめた規定ではない）: サンダーストームのコインはすべて投げてからダメージ、［はんこう］は手順 4 の効果（こんらんの AC6 に当たらない）、かげぶんしんは
  ダメージを受けたら（どく・こんらん・特殊能力のダメージでも）消えダメージカウンターの移動では消えない、スピードスターは効果を持っているのがだれかで分け、ダメージを受けたあとの
  反応ははたらく。

kyuura への報告事項（kyuura のデータ・記録は変えていない）: R団のストライクの「これ以降」と pcg-search.com の「これ以後」・カスミのギャラドスのサイトの「うち」（処理に影響しない）、
4 枚に最新の説明・照合の記録がない、新しい問い TS1・SS1 は kyuura の未解決の一覧にない。

## v0.61 で加えたもの（ワザ・にげる・残りHPではたらく特殊能力とトレーナーのダメージの 4 枚）

依頼の 4 枚（わるいギャラドス PMCG4-025・わるいダグトリオ PMCG4-043・タケシのオコリザル PMCG5-051・バトル場は穴だらけ! PMCG4-055）を、kyuura データの採用で、どのワザ・特殊能力・
トレーナーも登録して対応にしました（対応ポケモン 336 → 339・トレーナー 84 → 85・エネルギー 10。対応するカード 430 → 434。ワザの登録 571 → 574・特殊能力の登録 51 → 54。
PMCG1〜PMCG6 の未対応は 27 → 23 枚）。共通の処理は、相手のワザで「きぜつ」する時に使うダメージを与える特殊能力（`effects.BeamOnKnockOut`・`catalog.FINAL_BEAM`・決定
`knock_out_power`。こんじょうの続きの情報と再開を共通に使う）、「にげる」のあとにはたらく特殊能力（`effects.DamageOnOpponentRetreat`・`resolution.after_retreat`・
`engine._sinkhole_check`）、残りHPの決まった数ではたらく特殊能力の決まった時点（`effects.ReturnToDeckAtRemainingHp`・`kernel.settle_scram`。ワザの中のまとまりのあと・きぜつの判定の
窓・特殊能力・エネルギー・トレーナー・にげる・ポケモンチェックのあと）、トレーナーのダメージ（`effects.trainer_damage`・`AlternateCoinsUntilTailsDamage`・`resolution.trainer_damage_stop`。
`after_trainer` で使い終えたあとにきぜつを処理する）です。書き出しの形式は 19 のまま。新しいログのイベント `knock_out_power_declined`・`knock_out_power_declared`・
`knock_out_power_failed`・`knock_out_power_damage`・`scram`・`sinkhole_check`・`sinkhole_damage`・`digger_result`・`trainer_damage`・`trainer_damage_prevented`。カードごとの結果・
時点の根拠・未解決・互換性・検証は [reactive-powers-trainer-damage-v0.61.md](reactive-powers-trainer-damage-v0.61.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_reactive_powers_trainer_damage_v0_61.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 4 枚の登録・数・文面と登録の値の照らし合わせ・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `CardDataTest`・test_card_sources.py |
| ［ファイナルビーム］（使う機会・使わない・「水」エネルギーの数 × 20・「うら」・持ち主のコイン 1 枚・特殊状態・ガス・相手のワザ以外・Z9（v0.242 から弱点・抵抗力を計算せず止めない）・RB1・C18（v0.243 から双方が勝ちの条件を満たす場合だけ。v0.245 から使う答えの確かめでは止めない）・G40・HC2・保存と復元）・れいとうビーム | 印刷の文面・p.311・CR-POWER-OPTIONAL-DECLARATION | `FinalBeamTest` |
| ［おとしあな］（にげたプレイヤーのコイン・ベンチにもどったポケモンへの 20・「おもて」・ベンチのわるいダグトリオ・特殊状態とガス・ポケモンいれかえ・SH1・きぜつと番の続き）・つきおとす | 印刷の文面・p.311・p.325 | `SinkholeTest` |
| ［ずらかる］（ちょうど 10・おおあばれとスタジアム・相手のワザ・特殊状態・どく・SC1・SC2・［おとしあな］・［ファイナルビーム］・バトル場は穴だらけ!） | 印刷の文面 | `ScramTest` |
| バトル場は穴だらけ!（交互のコイン・ダメージを受けない状態・TD1・きぜつとサイド・最後のサイド） | 印刷の文面・p.235 の解説の記録（v0.28） | `DiggerTest` |
| 正式な開始からの対戦で監査がすべて通る | — | `tools/existing_effect_games.py --batch v0.61` |
| v0.60 までのカードの動きが変わらない | 固定した v0.60（`f2068f6`）との比較 | tools/engine_lockstep.py と作業用の道具（[reactive-powers-trainer-damage-v0.61.md](reactive-powers-trainer-damage-v0.61.md) 8 章） |

### 原典未確認・未解決

- 新しい停止コードは SH1・SC1・SC2・TD1 の 4 件、停止コードを付けた既存の問いは Z9・HC2（停止コード 128 件・未解決の裁定 129 件。上の「裁定が未解決」の表）。
- 再利用した問い: C18・G40・HC2・RB1・BZ2・v0.4b の `UNRESOLVED_PREVENTED_COIN_DAMAGE`・MH1。
- 実装上の判断（原典で確かめた規定ではない）: ［おとしあな］の時点（SH1 に当たらない場合は入れ替えのあと）、［ずらかる］の決まった時点（結果が時点で変わる場合は SC1 で止める）、
  バトル場は穴だらけ!のきぜつの処理を使い終えたあとにしたこと。

kyuura への報告事項（kyuura のデータ・記録は変えていない）: 新しい停止コード 4 件は kyuura の未解決の一覧にない、Z9 が［ファイナルビーム］で起こるようになった、pcg-search.com との
違い 2 件（わるいギャラドスの読点・バトル場は穴だらけ!の「抵抗カ」）、4 枚に最新の説明・照合の記録がない。

## v0.62 で加えたもの（前の番のワザの履歴を読むワザ・相手を手札にもどすワザの 5 枚とベロリンガ）

依頼の 6 枚（ピジョン PMCG1-066・オニスズメ PMCG2-034・オニドリル PMCG2-038・ピジョット PMCG2-043・タケシのダグトリオ PMCG6-060・ベロリンガ PMCG2-041）を、kyuura データの採用で、
どのワザも登録して対応にしました（対応ポケモン 339 → 345・トレーナー 85・エネルギー 10。対応するカード 434 → 440。ワザの登録 574 → 586・特殊能力の登録 54。PMCG1〜PMCG6 の
未対応は 23 → 17 枚）。共通の処理は、場のポケモンのワザの履歴（`kyuura_engine/history.py`・`PokemonInPlay.history`。使ったワザ `AttackUsed`・受けたワザと実際に受けた結果
`AttackReceived`・ワザ以外で受けたこと `OtherReceived`。宣言・解決の基盤のダメージと効果の要素・コマンドの前後の比べで記録し、進化・退化で消し、番の最初に古い記録を消す）、
相手を手札にもどす要素（`programs.ReturnOpponentToHand`。v0.42 の `zones.return_in_play_to_hand` を使う）、確定した修正の採用（`scripts/extract_kyuura_cards.py` の
`CONFIRMED_CORRECTIONS`・`correction_problems`）です。書き出しの形式 20（場のポケモンの `history`）。新しいログのイベント `mirror_move_none`・`reflect_received`、新しい拒否のコード
`PREVIOUS_ATTACK_NOT_USED`。カードごとの結果・履歴の意味と時点・ピジョンとオニスズメの違い・未解決・互換性・検証は [history-attacks-v0.62.md](history-attacks-v0.62.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_history_attacks_v0_62.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 6 枚の登録・数・履歴を読む型・採用の記録と外部照合・研究の対応表 | kyuura の印刷の文面・pcg-search.com | `RegistryTest`・test_card_sources.py |
| ベロリンガの確定した修正（名前・レベル）の当てはめと検査 | kyuura の CC-PMCG2-041-P234（修正のコミット f52a8e2） | `CorrectionTest` |
| ドリルホール（宣言のときの記録・前の自分の番・失敗した宣言・拒否された宣言・入れ替え・進化と退化・まねるワザ） | 印刷の文面・p.310・p.323「12」 | `UsedHistoryTest` |
| ピジョンのオウムがえし（新しいコイン・ピジョンのタイプ・「ワザをうけない」・MM1・MM2・ふきとばしの相手の選択） | 印刷の文面 | `RepeatReceivedTest` |
| オニスズメのオウムがえし（計算し直すダメージ・マヒ・OM1・OM2・未対応の効果・進化・［へんしん］・場をはなれる） | 印刷の文面・GR-2000-P321-ATTACK-DAMAGE | `ReflectReceivedTest` |
| ハリケーン（ついているカードすべて・きぜつ・控えなしの負け・「とうめい」・G37・RD9・SC1） | 印刷の文面・v0.42 の処理 | `HurricaneTest` |
| 書き出しの形式 20・先読みの方法・観測 | — | `SaveTest` |

kyuura への報告事項（kyuura のデータ・記録は変えていない）: MM1・MM2・OM1・OM2・ED1 は kyuura の未解決の一覧にない、5 枚に最新の説明・照合の記録がない、ベロリンガの修正は写しの元の
コミットにまだない、pcg-search.com との表記の違い 2 件。

## v0.63 で加えたもの（公開・非公開の状態を扱うトレーナー 4 枚）

依頼の 4 枚（ロケット団参上! PMCG4-062・くすぐりマシーン PMCG6-084・たたきつけろ!挑戦状 PMCG4-058・カツラのクイズ その3 PMCG6-082）を、kyuura データの採用で登録して対応に
しました（ポケモン 345・トレーナー 85 → 89・エネルギー 10。対応するカード 440 → 444。PMCG1〜PMCG6 の未対応は 17 → 13 枚）。共通の処理は、一時的に置いておくカード
（`GameState.set_aside` の `SetAsideCards`。物理的な置き場所の種類・持ち主・カード・見られるプレイヤー・出どころ・置いた番・もどす番。手札・山札・ベンチと混ぜない）と、
おもてのサイド（`GameState.face_up_prizes`。カードごと。サイドをはなれたら除く）です。期限のもどしは番の終わりの窓（`procedures.expire_at_turn_end`）で行います。書き出しの
形式 21。新しい決定の種類 `challenge_bench`・`quiz_card`・`quiz_attack`・`quiz_answer`、新しいログのイベント `prizes_revealed`・`set_aside_hand`・`set_aside_returned`・
`face_down_bench`・`face_down_revealed`・`challenge_bench_skipped`・`quiz_card_set`・`quiz_hint`・`quiz_answer`・`quiz_reveal`、ログの項目 `face_up`。新しい停止コード QZ1。
サイキックコントロールで使った番を終えるトレーナー（ロケット団員の「うら」）の番の終わりで、持ち主の番を終えようとしていた不具合を直しました。カードごとの順番・根拠・未解決・
互換性・検証は [hidden-card-trainers-v0.63.md](hidden-card-trainers-v0.63.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_hidden_card_trainers_v0_63.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 4 枚の登録・数・文面の確かめ・採用の記録と外部照合・研究の対応表・書き出しの表 | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| ロケット団参上!（使ったときのサイドだけ・取る・入れかえる・再利用・錯乱ジム・観測） | 印刷の文面 | `HereComesTeamRocketTest` |
| くすぐりマシーン（手札でないこと・手札を見る効果・期限のもどし・2 つのまとまり・対戦の終わり・「うら」の番の終わり・CH1・サイキックコントロール） | 印刷の文面・v0.56・v0.57・v0.58 の処理 | `TicklingMachineTest` |
| たたきつけろ!挑戦状（受ける・受けない・うらのベンチ・ベンチの空き・せまいジム・HC5・GG1・保存と復元・区別できないこと） | 印刷の文面・v0.31 の HC5・v0.59 の GG1 | `ChallengeTest` |
| カツラのクイズ その3（ヒントはワザの名前だけ・名前での判定・候補が置いたカードによらない・不正な答え・段階とワザの数・QZ1・山札が少ない・区別できないこと・保存と復元） | 印刷の文面 | `BlainesQuizTest` |
| 正式な開始からの対戦（v0.63 の 3 組・12 局） | — | `GamesTest` |

kyuura への報告事項（kyuura のデータ・記録は変えていない）: QZ1 は kyuura の未解決の一覧にない、4 枚に最新の説明・照合の記録がない、たたきつけろ!挑戦状の説明文の空行と名前の
空白（pcg-search.com と違う。処理は同じ）。

## v0.64 で加えたもの（化石の秘密のイシツブテの系統 3 枚と、「うら」が出るまで投げるコインの先読み）

依頼の 3 枚（イシツブテ PMCG3-034・ゴローン PMCG3-037・ゴローニャ PMCG3-038。化石の秘密。「タケシの」系統とは別のカード）を、kyuura データの採用で、5 つのワザを登録して対応に
しました（ポケモン 345 → 348・トレーナー 89・エネルギー 10。対応するカード 444 → 447。PMCG1〜PMCG6 の未対応は 13 → 10 枚。ワザの登録 586 → 591・特殊能力の登録 54）。
れんぞくいしなげは新しい型 `CoinsUntilTailsDamage(10)`（要素 `Damage(OPP, HeadsUntilTails(10))`）で、実際の対戦では「うら」が出るまで上限なしに 1 枚ずつ投げます
（`coins.flip_until_tails`。ログ `coin_flip` の項目 `until`）。1 枚目が「うら」なら基本となるダメージ 0 の「ダメージを与えなかった」で、ワザの失敗ではありません。宣言の前の
先読みは、「おもて」の数を後の処理の結果（計算の木・残りの HP でまとめた最終ダメージ・受けたダメージで量が決まる返す効果の結果）が同じになる有限の組に分け、組の代表だけを試します
（`resolution/unbounded.py`。`Oracle.coin_run`・`RecordingRandom.record_run`。`MAX_BRANCHES` は変えていない）。根拠の前提（対応する計算の操作・ダメージカウンターの単位）を満たさない
場はエンジンの未対応 `UNSUPPORTED_UNBOUNDED_COIN_PREFLIGHT`（問い `unbounded_coin_preflight`。研究の対応表の停止コードに入れていない。今の写しでは起こらない）。かたくなる・じばくは
既存の `ZeroDamageBelowNextTurn(40)`・`SelfDestruct(100, 20, True)` に書き方の違いを 1 通りずつ加えました。書き出しの形式は 21 のまま、公開の API・決定の種類は変えていません。
新しい未解決の裁定はありません（停止コード 133 件・未解決の裁定 135 件）。カードごとの判断・有限の組の根拠・互換性・検証は
[geodude-line-unbounded-coins-v0.64.md](geodude-line-unbounded-coins-v0.64.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_geodude_line_v0_64.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 3 枚の登録・数・型・書き方の違いの範囲・カード id の分岐がないこと | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| れんぞくいしなげ（コインの数・ログ・乱数の使い方・250 枚・計算・防ぐ効果の停止・こんらん・ワザの履歴。3 つの先読みの方法） | 印刷の文面・p.321 の段階（既存の処理） | `StoneBarrageTest` |
| 先読みの有限の組（周期性・代表と全数の答えの一致・［ずらかる］・こうらがえし・直接作った計算・前提を満たさない計算の停止） | docs 3.2 節の議論 | `PreflightFinitenessTest` |
| こんじょうの決定の保存と復元・ゆびをふる・オウムがえし（MM2） | 既存の処理 | `InteractionTest` |
| かたくなる（30・40・50・ダメージ以外の効果） | 印刷の文面・v0.45 の `ZERO_IF_BELOW` | `GravelerTest` |
| じばく（順番・同時のきぜつ・ディフェンダーでの自分へのダメージ） | 印刷の文面・v0.39 の `SelfDestruct` | `GolemTest` |
| 正式な開始からの対戦（v0.64 の 4 組） | — | `GamesTest` |

kyuura への報告事項（kyuura のデータ・記録は変えていない）: 3 枚に最新の説明・照合の記録がない、かたくなる・じばくの書き方がほかのカードと違う（意味は同じ。pcg-search.com の文面と同じ）。

## v0.65 で加えたもの（ワザの最中の任意の決定と、変わり身の術・カスミのドククラゲ・タケシのサイドン）

依頼の 3 枚を、kyuura データの採用で、どのワザも、特殊能力も、トレーナーも登録して対応にしました。

- キョウ秘伝,変わり身の術 PMCG6-083
- カスミのドククラゲ PMCG5-033（［にげこむ］・クラゲどく）
- タケシのサイドン PMCG5-055（［ベンチガード］・ラリアット）

数は次のとおりです。

| | v0.64 | v0.65 |
|---|---|---|
| ポケモン | 348 | 350 |
| トレーナー | 89 | 90 |
| エネルギー | 10 | 10 |
| 対応するカード | 447 | 450 |
| PMCG1〜PMCG6 の未対応 | 10 枚 | 7 枚 |
| ワザの登録 | 591 | 593 |
| 特殊能力の登録 | 54 | 56 |
| トレーナーの登録 | 89 | 90 |

［にげこむ］の処理に使う文面は、このリポジトリの v0.18b の p.100 の記録（2026-10-14 に読んだ最新の説明と解説）の再利用です。v0.65 では原典を開いていません。

3 つの効果は、ワザを受ける側のプレイヤーが既存のワザの途中の決定で選びます（`ninja_trick`・`reaction_switch`・`bench_guard`。再開先 `"attack"`）。

| 効果 | 時点 |
|---|---|
| 変わり身の術 | 宣言のあと・ワザの要素の前 |
| ［ベンチガード］ | 控えのダメージを計算したあと・のせる前 |
| ［にげこむ］ | ダメージのまとまりのあと・ダメージ以外の要素の前 |

- 続きの情報は決定の `context` の明示的なデータで持ちます。
- 保存と復元・不正な答え・先読み・コインを投げ直さないことを確かめました。
- 新しい停止コードは NT1〜NT3・RX1・FL1・BG1・BG2・KD1 の 8 件です（停止コード 141 件・未解決の裁定 143 件）。
- ワザでないダメージの［ベンチガード］は、エンジンの未対応 `UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK` です。
- 書き出しの形式は 21 のままです。
- だつりょくえきの DR1・DR6 は未解決のままです。

詳しくは [reactive-decisions-v0.65.md](reactive-decisions-v0.65.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_reactive_decisions_v0_65.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 3 枚の登録・数・型・［にげこむ］の文面の出典・宣言できないこと・カード id の分岐がないこと | kyuura の印刷の文面・pcg-search.com・v0.18b の記録 | `RegistrationTest`・test_card_sources.py |
| ［にげこむ］（時点・決める人・入れ替え・ダメージ以外の効果とそのコインを受けない・使わないとき・受けたときの特殊状態・かがくへんかガス・控えがいない・0 ダメージ・れんぞくいしなげのあと・KD1・保存と復元・不正な答え） | v0.18b の p.100 の記録 | `FleeTest` |
| 変わり身の術（つける条件・入れ替えのあとの対象・使わないとき・バトル場をはなれた時のトラッシュ・きぜつとサイド・NT1〜NT3・RX1・保存と復元・不正な答え） | 印刷の文面 | `NinjaTrickTest` |
| ［ベンチガード］（10・20・サイドン 2 匹・0 ダメージ・かがくへんかガス・ショックアイ・BG1・BG2・KD1・保存と復元・ワザでないダメージの未対応） | 印刷の文面 | `BenchGuardTest` |
| ラリアット・クラゲどく・観測 | 印刷の文面 | `AttackTest`・`ObservationTest` |
| 正式な開始からの対戦（v0.65 の 4 組） | — | `GamesTest` |

kyuura への報告事項（kyuura のデータ・記録は変えていない）:

- 3 枚に最新の説明・照合の記録がない。
- ［にげこむ］の kyuura の文面に「ダメージ以外の効果」を受けない文がない（pcg-search.com・p.100 と違う。処理は p.100 にしたがうので変わらない）。
- kyuura は p.100 を確かめていない。
- 新しい未解決 8 件は kyuura の未解決の一覧にない。

## v0.68 で加えたもの（ガルーラ・キョウのベトベトン・イマクニ？のドードーと、マチスの秘策の受け付けの修正）

PMCG1〜PMCG6 の残りのポケモン 3 枚を対応にしました。

- ガルーラ PMCG2-046（v0.34 から保留。利用者が示した訂正の文面を写しの作り直しで当てはめた）
- キョウのベトベトン PMCG6-023（［だつりょくえき］は採用の仕様。v0.17c の照合の記録で登録）
- イマクニ？のドードー PMCG6-074（簡略化した仕様）

数は次のとおりです。

| | v0.67 | v0.68 |
|---|---|---|
| ポケモン | 350 | 353 |
| トレーナー | 94 | 94 |
| エネルギー | 10 | 10 |
| 対応するカード | 454 | 457 |
| PMCG1〜PMCG6 の未対応 | 3 枚 | 0 枚 |
| ワザの登録 | 593 | 597 |
| 特殊能力の登録 | 56 | 58 |
| トレーナーの登録 | 94 | 94 |

- ガルーラ: こどものおつかいはコインなしで 1 枚引く（`DrawCardsAttack(1)`。乱数を使わない）、れんぞくパンチは 4 枚のコイン ×20。文面は利用者が示した訂正（`USER_PROVIDED_CORRECTIONS`。
  記録の id・コミットを持たない。エンジンは画像を見ていない）です。
- キョウのベトベトン: ［だつりょくえき］は DR1（自動的にはたらく）・DR6（ダメージのあと・追加の効果の前）を採用の仕様にしました（公式の裁定ではない。kyuura の論点は UNRESOLVED のまま）。
  コインは持ち主、「おもて」なら持ち主が選ぶ決定 `energy_drain_discard`（ワザの途中の決定。続きの情報は決定の `context`）。DR8・DR13 は停止コード、DR18 は C34/C35。
- イマクニ？のドードー: ハモるはすぐに 30 ダメージ、［にげまくり］は投げる動作を処理しない（ふつうの「にげる」。にげるエネルギー 0）。公式の裁定・エラッタではない簡略化した仕様です。
- マチスの秘策: 相手のコマンドを受け付けるかを、公開の情報（対応しているカードの一覧）だけから作ったありうるカードで確かめるようにしました。見えないデッキの中身で受け付けるかが変わりません。
  相手のうらのカードを 2 枚以上指定するコマンドは `UNSUPPORTED_SECRET_PLAN_IDENTITIES`（エンジンの未対応）。
- 停止コード 149 件・未解決の裁定 151 件。書き出しの形式は 22 のまま。

詳しくは [final-pmcg-cards-v0.68.md](final-pmcg-cards-v0.68.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_final_pmcg_cards_v0_68.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 登録・数・型・簡略化した型の文面の確かめ・利用者の訂正の検査 | 利用者が示した訂正・kyuura の印刷の文面・p.49 の照合の記録・docs 4 章 | `RegistrationTest`・test_card_sources.py |
| ガルーラ（コインなしで引く・山札 0 枚・れんぞくパンチの 0〜4 枚の「おもて」） | 利用者が示した訂正・印刷の文面 | `KangaskhanTest` |
| だつりょくえき（コイン・決定・不正な答え・きぜつ・ベンチ・特殊状態の時点・ガス・特殊能力のダメージ・返す効果・DR8・DR13・DR18） | p.49・採用の仕様 | `EnergyDrainTest` |
| イマクニ？のドードー（30・エネルギー・こんらん・まねたハモる・宣言できない・にげる 0） | docs 4 章 | `ImakuniDoduoTest` |
| マチスの秘策の受け付けが見えないデッキによらない（利用者の再現例・2 枚以上の指定） | — | `SecretPlanLeakTest` |
| 正式な開始からの対戦（v0.68 の 4 組） | — | tools/existing_effect_games.py `--batch v0.68` |

## v0.67 で加えたもの（マチスの秘策と、先読みのフォールバックの修正）

依頼の 1 枚のトレーナーを、kyuura データの採用で対応にしました。

- マチスの秘策 PMCG5-093

数は次のとおりです。

| | v0.66 | v0.67 |
|---|---|---|
| ポケモン | 350 | 350 |
| トレーナー | 93 | 94 |
| エネルギー | 10 | 10 |
| 対応するカード | 453 | 454 |
| PMCG1〜PMCG6 の未対応 | 4 枚 | 3 枚 |
| ワザの登録 | 593 | 593 |
| 特殊能力の登録 | 56 | 56 |
| トレーナーの登録 | 93 | 94 |

- うらのカードは `GameState.face_down_cards` に持ち、v0.63 の置いておくカード（`SetAsideCards`）とは別の状態です。うらのあいだ、カードの定義は「たねポケモン」だけが決まった定義
  （`cards.FACE_DOWN_DEFINITION`）で、ほかの項目を読むと FD1。
- おもてにする時: 自分の番に選んで（新しいコマンド `RevealFaceDown`）・ワザ・特殊能力・進化・にげる・ダメージや効果を受ける時。全体に働く効果ではおもてにしない（かがくへんかガスの
  p.277 の解説の記録の再利用）。たねポケモンでなければ、ついているカードごとトラッシュ（きぜつではない。サイドは取られない）。
- 本当のカードは持ち主だけに見えます（観測の `real`・ログの写しの uid を除く）。相手のコマンドの処理が本当のカードを使ったら、ありうるカードのすべてで受け付けるかを確かめます
  （`engine._identity_independent`。組が 256 を超えたら `UNSUPPORTED_SECRET_PLAN_IDENTITIES`）。
- 新しい停止コードは FD1・FD2 の 2 件です（停止コード 147 件・未解決の裁定 149 件）。エンジンの未対応 `UNSUPPORTED_SECRET_PLAN_LOST_TARGET`・`UNSUPPORTED_SECRET_PLAN_IDENTITIES`・
  `UNSUPPORTED_LEGACY_PREFLIGHT`。
- 先読みのフォールバックの修正: ワザを使うポケモンにお上品攻撃がついている・場にうらのカードがあるとき、試す結果の数が上限を超えても v0.13 の止める関数で確かめず
  `UNSUPPORTED_PREFLIGHT_LIMIT`、比べる方法 legacy はすべての結果を試す方法（`flow.legacy_unknown_features`）。上限の数は 4,096 のまま。
- 書き出しの形式 22（最上位の `face_down_cards`）。

詳しくは [secret-plan-preflight-v0.67.md](secret-plan-preflight-v0.67.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_secret_plan_v0_67.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 登録・型・うらの定義 | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| うらにして出す（どの種類のカードでも・0 枚・手札なし・ベンチに空きなし・カードの保存則・FD2） | 印刷の文面 | `PlacementTest` |
| 見えない情報（観測・ログの写しが本当のカードによらない・uid を除く） | 印刷の文面 | `HiddenInformationTest`・log_audit.py の `observation_problems` |
| おもてにする時・トラッシュ（選んで・相手のワザのダメージ・自分のワザ・にげる・進化・全体に働く効果ではおもてにしない・拒否で状態を変えない） | 印刷の文面・p.277 の解説の記録 | `RevealTest` |
| 受け付けるかが本当のカードによらない（［のろい］・突風・［へんしん］） | — | `IdentityIndependenceTest` |
| 先読みのフォールバックの修正 | v0.66 の文書 2.5 節 | `PreflightFallbackTest` |
| 正式な開始からの対戦（v0.67 の 4 組） | — | `GamesTest`・tools/existing_effect_games.py `--batch v0.67` |

## v0.66 で加えたもの（お上品攻撃・ナツメのESP・カスミの勝負）

依頼の 3 枚のトレーナーを、kyuura データの採用で対応にしました。

- お上品攻撃 PMCG5-074
- ナツメのESP PMCG6-087
- カスミの勝負 PMCG5-068

数は次のとおりです。

| | v0.65 | v0.66 |
|---|---|---|
| ポケモン | 350 | 350 |
| トレーナー | 90 | 93 |
| エネルギー | 10 | 10 |
| 対応するカード | 450 | 453 |
| PMCG1〜PMCG6 の未対応 | 7 枚 | 4 枚 |
| ワザの登録 | 593 | 593 |
| 特殊能力の登録 | 56 | 56 |
| トレーナーの登録 | 90 | 93 |

| 効果 | 決定 | 時点 |
|---|---|---|
| お上品攻撃 | `damage_reduction`（ワザを使ったプレイヤー。減らす量） | ワザのダメージの計算の 5 段階（プラスパワーのあと・6〜8 段階の前） |
| ナツメのESP | `esp_redo`（ワザを使ったプレイヤー） | ワザの説明文のコインを投げた直後・結果を使う前 |
| カスミの勝負 | `janken_hand`（使ったプレイヤー → 相手の順。両方が決めてから見せる） | トレーナーの効果 |

- お上品攻撃の有効期限の行き先は手札です（`TrainerEffect.expiry_destination`。kyuura の card_differences の PMCG5-074）。きぜつしたらトラッシュ。
- 続きの情報は決定の `context` の明示的なデータで持ちます。保存と復元・不正な答え・先読み・コインを投げ直さないことを確かめました。
- 新しい停止コードは CA1・ES1〜ES3 の 4 件です（停止コード 145 件・未解決の裁定 147 件）。コードのない問い ES0。
- お上品攻撃の減らす量の決定を出せない呼ぶ側（返す効果のダメージなど）は、エンジンの未対応 `UNSUPPORTED_DAMAGE_REDUCTION_DECISION` です。
- 書き出しの形式は 21 のままです。
- だつりょくえきの DR1・DR6 は未解決のままです。

詳しくは [optional-trainers-v0.66.md](optional-trainers-v0.66.md)。

### 実装済み・テスト済み

テストのファイルは tests/test_optional_trainers_v0_66.py です。

| 項目 | 根拠 | テスト |
|---|---|---|
| 3 枚の登録・型・新しい問いのコード | kyuura の印刷の文面・pcg-search.com | `RegistrationTest`・test_card_sources.py |
| お上品攻撃の 5 段階（減らす量・不正な答え・プラスパワー・なぞのかべ・ディフェンダー・こうらがえし・控えと自分へのダメージ・CA1・保存と復元） | GR-2000-P321-DAMAGE-ORDER・CR-SHELL-ATTACK-ATTACKER-PLUSPOWER・GR-2000-P319-HP-AND-DAMAGE | `CharityDamageStepTest` |
| お上品攻撃の期限（相手の番の終わりに手札・きぜつでトラッシュ） | kyuura の card_differences の PMCG5-074 | `CharityExpiryTest` |
| お上品攻撃とれんぞくいしなげ（選べる量が増える・先読みの組） | v0.64 の組の根拠 | `CharityUnboundedCoinTest` |
| ナツメのESP（はかいビーム・こまったねんりき・かいふくりんぷん・やみのこえ・不正な答え・保存と復元・番の終わり・2 枚・ES1〜ES3） | 印刷の文面 | `EspTest` |
| カスミの勝負（9 通りの手・1 人目の手が見えない・手札 0 枚と山札の不足・同じ番の 2 回目・決める人・サイキックコントロール） | 印刷の文面 | `MistysDuelTest` |
| 正式な開始からの対戦（v0.66 の 4 組） | — | tools/existing_effect_games.py `--batch v0.66` |

kyuura への報告事項（kyuura のデータ・記録は変えていない）:

- 3 枚に最新の説明・照合の記録・裁定の記録がない。
- お上品攻撃の kyuura の文面と pcg-search.com の文面に、「とき」と「時」の書き方の違いがある（処理は同じ）。
- 新しい未解決 4 件は kyuura の未解決の一覧にない。

## v0.69: kyuura の形式 3 のカードデータへの移行と、拡張パック以外の商品の同じカード 96 枚

[equivalent-non-pack-cards-v0.69.md](equivalent-non-pack-cards-v0.69.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元を kyuura `7d3f4ca`（形式 3）に上げた。v0.68 の 457 枚の処理に使う欄は、kyuura が当てはめた修正の欄のほかは同じ | 実装済み・テスト済み | kyuura data/cards.json・data/curation/card_corrections.json | test_cards.py `ProvenanceTest`・test_history_attacks_v0_62.py `CorrectionTest`・test_final_pmcg_cards_v0_68.py `RegistrationTest` |
| ベロリンガ・ガルーラの修正は kyuura の台帳を確かめ、写しに当てはめ直さない | 実装済み・テスト済み | FIX-PMCG2-041-ATK0-NAME・FIX-PMCG2-041-LEVEL・FIX-PMCG2-046-ATK0-TEXT | 同上 |
| 拡張パック以外の商品の、登録したカードと処理に使う欄が同じ 96 枚（`pool_v0_69`）。元のカードの登録を id ごとに写す（`EQUIVALENT_CARDS`）。基本エネルギー 12 枚は登録なし | 実装済み・テスト済み | kyuura data/engine_targets.json（`mechanically_equivalent`）・元のカードの根拠 | test_equivalent_non_pack_cards_v0_69.py `TableTest`・`ParityTest`・`RecordTest` |
| 同じ名前の 4 枚の制限は id をまたいで数える。進化は名前と段階で決まる | 実装済み・テスト済み | p.308・p.310 | 同 `DeckTest`・`MixedEvolutionTest` |
| 無色2個エネルギーの新しい id（8 枚）は 1 枚で無色 2 個・基本エネルギーカードではない | 実装済み・テスト済み | v0.58 の登録（名前・種類・個数） | 同 `DoubleColorlessTest`・`DceUnitsReprintTest`・`DceRetreatReprintTest` |
| 新しい id の特殊能力・トレーナー・決定と再開（元のカードの仕組みのテストを新しい id で走らせる） | 実装済み・テスト済み | 元のカードの記録 | 同 `…ReprintTest`（16 クラス） |
| マチスの秘策の受け付けるかの確かめは、処理の同じカードを 1 枚で代表する（試すカードは v0.68 と同じ 457 枚） | 実装済み・テスト済み | v0.68 の 5 章の方針（公開の情報だけで決める） | 同 `SecretPlanPoolTest` |
| 2001 年に発売したカード 10 枚（NIP）は、発売日を変えずに持ち、2000.02.14 版のルールで処理する | 実装済み・テスト済み | kyuura data/engine_targets.json の発売日 | 同 `RecordTest.test_released_after_rule_base` |
| 96 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（元のカードの照合を再利用） | — |

## v0.70: 拡張パック以外の商品のポケモン 82 枚（既存の効果の再利用）

[non-pack-effect-reuse-v0.70.md](non-pack-effect-reuse-v0.70.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 拡張パック以外の商品のポケモン 82 枚（`pool_v0_70`。kyuura の `reuse_candidate`）。どのワザも既存の効果の型の登録（説明文のないワザ 51・説明文のあるワザ 85） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用。LD-・CC-・CR-・UQ-・エラッタはない） | test_non_pack_effect_reuse_v0_70.py `TargetTest`・`UnsupportedWithoutRegistrationTest`・`RecordTest` |
| ダメージのない型 2 つ: ぐるぐる（`StatusByCoinWithoutDamage`）・たいでん（`AttachEnergyFromDiscardToSelf`。ちょうど 1 枚） | 実装済み・テスト済み | 既存の要素（`Status`・`AttachFromDiscard`）の並び | 同 `SwirlTest`・`StaticChargeTest` |
| こうそくいどう（カツラのポニータ・レディバ）の説明の書き方を `DamageThenSelfBarrierOnHeads` に 1 通り加えた | 実装済み・テスト済み | v0.37 の「しんだふり」と同じ文 | 同 `ReusedTypeTest`・`UnsupportedWithoutRegistrationTest` |
| 必要なエネルギーが「水」だけのみずでっぽう・ハイドロポンプ 6 つは `ExtraEnergyDamage`（HC4 は当てはまらない） | 実装済み・テスト済み | v0.6 の型 | 同 `TargetTest`・`ReusedTypeTest` |
| 同じデータの 12 枚は登録の値を共有する（`SAME_DATA_CARDS_V0_70`） | 実装済み・テスト済み | kyuura の同じカードの組・写しのデータ | 同 `SharedEntriesTest` |
| PR1-069 の名前「？？？」→「ミュウ」（写しの作り直しで当てはめる利用者が示した訂正。名前だけ） | 実装済み・テスト済み | 利用者の同定と、利用者が示したカード画像（エンジンは画像を見ていない。補助資料の URL の本文は取得していない） | 同 `AncientMewTest`・`ExtractionCorrectionTest`・`RecordTest` |
| マチスの秘策の試すカードは 527 枚（公開の情報だけ。上限 512 は変えていない） | 実装済み・テスト済み | v0.68・v0.69 の方針 | 同 `SecretPlanCandidatesTest`・test_final_pmcg_cards_v0_68.py `SecretPlanLeakTest` |
| 82 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（日本語の文面は pcg-search.com の転記。同じサイトでは独立した照合にならない） | — |
| GD5-007「カツラのウィンディ」・IP2-032「ウィンディ」（表記の違う同じ名前の制限） | 未対応 | 対象外（別の検討が要る） | — |

## v0.71: 拡張パック以外の商品の再録 78 枚（効果の文面の違い）

[reprint-text-variants-v0.71.md](reprint-text-variants-v0.71.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 再録のトレーナー 67 枚・ポケモン 11 枚（`pool_v0_71`。kyuura の `reuse_candidate`）。元のカードの登録から作る（`effects.REPRINT_CARDS`） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面と、元のカードの記録の最新の説明（GR-P43-P6-LATEST-DESCRIPTION による当てはめ。独立した照合ではない） | test_reprint_text_variants_v0_71.py `TargetTest`・`RegistrationTest`・`RecordTest`・`UnsupportedWithoutRegistrationTest` |
| きずぐすりの再録の版は 2 個のっていれば 2 個（元のカードの最新の説明と解説）。いれかえ・突風・エネルギー回収の既存の止める処理（GW5・ER9・ER10 など）はそのまま | 実装済み・テスト済み | 元のカードの照合の記録（p.254 ほか）の再利用 | 同 `ReusedLatestDescriptionTest` |
| エネルギー転送の再録の版（GD4-015・QSG-048）: 基本エネルギーカード 1 枚・見せる・選ばなくてよい | 実装済み・テスト済み | この版の印刷の文面 | 同 `EnergySearchReprintTest` |
| ポケモンジム第1弾の元気のかけら（GD1-017）: 使うための条件・ちょうど 1 枚・ベンチに出してから HP の半分のカウンター | 実装済み・テスト済み | この版の印刷の文面 | 同 `ReviveGymTest` |
| プロモのリザードンの「ほのおのうず」（PR1-030）: エネルギーカード 2 枚をワザの効果でトラッシュ・足りなければダメージ 0 | 実装済み・テスト済み | この版の印刷の文面 | 同 `FireSpinPromoTest` |
| ポケモン図鑑の名前の空白の違い（同じ名前 4 枚の数え方だけでまとめる） | 実装済み・テスト済み | 写しのデータ（データで書いた組） | 同 `SameNameTest` |
| なんでもなおしの再録の版（対象を「あなたの対戦ポケモン」と書く） | 実装済み（v0.71 は FH1 の止める範囲のまま。v0.72 で自分の対戦ポケモンだけを回復するように直した。下の v0.72） | v0.55 の処理 | 同 `ReusedLatestDescriptionTest` |
| 78 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| マチスの秘策の試す回数の上限を超える経路（v0.70 の文書の「529 回」） | 未確認（条件つきの見積もり。経路に入る盤面は見つけていない） | コードの確かめと計測 | — |

## v0.72: 拡張パック以外の商品のポケモン 43 枚と、再録のなんでもなおし・ポケモン図鑑の扱い

[status-coins-effect-reuse-v0.72.md](status-coins-effect-reuse-v0.72.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 拡張パック以外の商品のポケモン 43 枚（`pool_v0_72`。kyuura の `new_effect_needed`）。ワザ 77 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | test_status_coins_effect_reuse_v0_72.py `TargetTest`・`UnsupportedWithoutRegistrationTest`・`RecordTest` |
| 新しい型 8 つ（エアロブラスト・ゆめみのまい／くさいにおい・ねむけどく・めざめのキッス・きゅうけつ（取りのぞいてよい）・デンキとばし・おつきみ・つのでなげる） | 実装済み・テスト済み | 印刷の文面と既存の規定（Z23・p.309・CR-TRANSPARENCY-ENERGY-BOMB など） | 同 `AeroblastTest`・`SelfAndOpponentStatusTest`・`PoisonAndSleepTest`・`WakeUpKissTest`・`OptionalDrainTest`・`MoveOneEnergyTest`・`MoonGazeTest`・`SwitchTest` |
| 既存の型の書き方 8 つ（しっぽをふる・こうそくいどう・れんぞくいわなげ・じしん・いわふうじ・マッハパンチ・はかいビーム・たまなげ） | 実装済み・テスト済み | 型の引数と結びつけた書き方 | 同 `UnsupportedWithoutRegistrationTest`・`ReusedTypeTest` |
| ゆめみのまいで両方の対戦ポケモンがねむりになる | 未解決で止める（既存の `UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER`。ポケモンチェックの前に対戦を止める） | v0.3b の規定 | 同 `SelfAndOpponentStatusTest` |
| きゅうけつの「取りのぞいてよい」 | 実装済み（与えたぶんを取りのぞくかどうかの選択。実装上の読み方） | 印刷の文面 | 同 `OptionalDrainTest` |
| エアームド（PF3-009）の「こうそくいどう」（必要なエネルギーに「鋼」） | 実装済み（ふつうの対戦では「鋼」のエネルギーがないので使えない。［へんしん］で確かめた） | 印刷の文面 | 同 `ReusedTypeTest` |
| 同じデータの 10 枚の登録の共有（`SAME_DATA_CARDS_V0_72`） | 実装済み・テスト済み | 写しのデータ | 同 `SharedEntriesTest` |
| 再録のなんでもなおし（8 枚）: 自分の対戦ポケモンだけを回復。特殊状態がなければ FH2 | 実装済み・テスト済み（FH2 は未解決で止める） | この版の印刷の文面 | test_reprint_text_variants_v0_71.py `test_full_heal_reprints_cure_only_the_own_active` |
| 再録のポケモン図鑑（2 枚）: 「最大5枚」の 0 枚は PD2。1〜5 枚は今までどおり | 実装済み・テスト済み（PD2 は未解決で止める） | この版の印刷の文面 | 同 `test_pokedex_reprints_stop_only_on_zero` |
| 43 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.73: 拡張パック以外の商品の、検索・回収・ドローのトレーナー 18 枚

[search-recovery-trainers-v0.73.md](search-recovery-trainers-v0.73.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 18 枚（`pool_v0_73`。kyuura の `new_effect_needed` のトレーナー）。10 の処理 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用）。超エネルギー回収はエラッタの記録 | test_search_recovery_trainers_v0_73.py `RegistrationTest` |
| 元気のかたまり（手札のエネルギーカード 2 枚 → トラッシュのたねポケモン 1 枚をベンチへ。カウンターなし。ES2 の版だけベンチに空きがないと使えない） | 実装済み・テスト済み（MR1 は未解決で止める） | 印刷の文面 | 同 `MaxReviveTest` |
| 熱血!（山札の上 3 枚をトラッシュ → その中の「炎」の基本エネルギーカードを手札へ。切らない） | 実装済み・テスト済み（山札不足は HC6。レインボーエネルギーは v0.254 まで FV1 で止めた。v0.255 から止めず、手札に加えない） | 印刷の文面 | 同 `FervorTest` |
| マスターボール（上の 7 枚のうちのポケモンのカードから必ず 1 枚 → 切る） | 実装済み・テスト済み（山札 7 枚未満は ML1 で止める） | 印刷の文面 | 同 `MasterBallTest` |
| 化石の発掘・月の石・ポケモン再転送（`CardFilter` の名前の完全一致・ポケモンのタイプ） | 実装済み・テスト済み（ポケモン再転送の対象なしは ST1） | 印刷の文面 | 同 `FossilMoonRetrieverTest`・`RegistrationTest.test_card_filter_pokemon_type_and_exact_name` |
| スーパーポケモン回収（コイン → 自分の場のポケモンとついているすべてのカードを手札へ。バトル場なら交代、最後の 1 匹なら負け） | 実装済み・テスト済み | 印刷の文面と p.311 の規定 | 同 `ScoopUpAndTeleporterTest` |
| マサキの転送装置（コイン → 4 枚引く。引けるだけ） | 実装済み・テスト済み | 印刷の文面と p.312 の規定 | 同 `ScoopUpAndTeleporterTest` |
| 超エネルギー回収（手札 2 枚 → 基本エネルギーカード最大 4 枚。トラッシュしたカードを除く） | 実装済み・テスト済み（SR1・SR2 は未解決で止める） | kyuura ERR-SUPER-ENERGY-RETRIEVAL の最新の説明（p.292 の引用の再利用。適用開始日は未確認） | 同 `SuperEnergyRetrievalTest`・`RegistrationTest.test_research_check_rejects_a_wrong_id_quote_or_condition` |
| パソコン大暴走！（お互い最大 5 枚 → 使ったプレイヤーの番が終わる） | 実装済み・テスト済み | 印刷の文面 | 同 `ComputerErrorTest` |
| 同じデータの 6 枚の登録の共有（`SAME_DATA_CARDS_V0_73`。マスターボールの 2 つの組はまとめない） | 実装済み・テスト済み | 写しのデータ | 同 `RegistrationTest` |
| 18 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は pcg-search.com の転記） | — |

## v0.74: 拡張パック以外の商品のスタジアム 13 枚

[remaining-stadiums-v0.74.md](remaining-stadiums-v0.74.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 13 枚（`pool_v0_74`。kyuura の `new_effect_needed` のスタジアム）。4 つの名前・印刷の文面 6 組 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | test_remaining_stadiums_v0_74.py `RegistrationTest` |
| 置き方の段落（イントロパック・プロモの書き方、PRN-027 の英語を併記した段落）の全文の照合 | 実装済み・テスト済み | 印刷の文面 | 同 `RegistrationTest.test_text_and_values_are_checked_together` |
| 使った記録の系統（同じ名前）と FG1 の範囲の修正（名前の違うスタジアムの記録では止めない） | 実装済み・テスト済み（FG1・RS1 は未解決で止める） | 実装上の判断（回数の数え方は記録で決まらない） | 同 `UseCountTest` |
| ラッキースタジアム（コイン →「おもて」なら 1 枚引く。引けるだけ） | 実装済み・テスト済み | 印刷の文面と p.312 の規定 | 同 `UseCountTest` |
| ラッキースタジアム PRN-027（「自分の番ごとに1回」がない）: 最初の 1 回 | 実装済み・テスト済み（同じ番の再使用は LK1 で止める） | 印刷の文面（英語の併記・wording の分類で補わない） | 同 `UseCountTest.test_prn027_first_use_and_repeat_boundary` |
| エネルギースタジアム（コイン →「おもて」ならトラッシュの基本エネルギーカード 1 枚を見せて手札へ） | 実装済み・テスト済み（トラッシュにないときは EN1） | 印刷の文面 | 同 `EnergyStadiumTest` |
| キョウの忍者ジム（コイン →「おもて」なら山札の「キョウのたねポケモン」1 枚をベンチへ → 切る） | 実装済み・テスト済み（候補なし・ベンチに空きなしは NJ1、GG1） | 印刷の文面 | 同 `NinjaGymTest` |
| ポケモンタワー（トラッシュから手札に加える部分だけを消す。ワザ・特殊能力・トレーナーの全経路） | 実装済み・テスト済み（効果がすべて消えるトレーナーは PT1） | 印刷の文面。ふしちょうは CR-PHOENIX-TIMING・CR-PHOENIX-RETURN の再利用 | 同 `PokemonTowerTest` |
| ふしちょう・［つりあげる］の機会をタワーの下で出さない | 実装済み・テスト済み | 実装上の正規化（使っても使わなくても状態が同じ。使えないと決めたのではない） | 同 `PokemonTowerTest.test_phoenix_is_not_offered`・`test_entry_power_reel_in_is_not_offered` |
| `BENCH_FROM_DECK` の選べるものの数を相手の観測に見せない（v0.32 からのワザ・特殊能力も） | 実装済み・テスト済み | 見えない情報の扱い（意図した変更） | 同 `NinjaGymTest`・tests/log_audit.py `observation_problems` |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は pcg-search.com の転記） | — |

## v0.75: 拡張パック以外の商品の、山札・トラッシュのカードを選ぶ・エネルギーをつけるポケモン 15 枚

[search-energy-pokemon-v0.75.md](search-energy-pokemon-v0.75.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 15 枚（`pool_v0_75`。kyuura の `new_effect_needed` のポケモン）・ワザ 30 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | test_search_energy_pokemon_v0_75.py `RegistrationTest` |
| ポケモンタワーの場での P19 の過剰な停止の修正 | 実装済み・テスト済み（タワーのない場は P19 のまま） | ふしちょうは使っても状態が同じ（v0.74 の正規化） | 同 `PhoenixGasTowerTest` |
| しらせる（引く → 入れ替え。控えがいなければ使えない） | 実装済み・テスト済み | 印刷の文面と p.312 | 同 `AlertTest` |
| くらげのむれ（名前の決まったポケモンを好きなだけ） | 実装済み・テスト済み | 印刷の文面 | 同 `JellyfishPodTest` |
| おにびあつめ（「おもて」の数ぶん。不足は FC1・レインボーは RB5・タワーで消える） | 実装済み・テスト済み | 印刷の文面 | 同 `CallWillOTheWispTest` |
| 山札からつける（もえあがる・じゅうでん・しおまねき・エナジーサポート） | 実装済み・テスト済み（しおまねきの 0 枚は HC7） | 印刷の文面と GR-2000-P312-DECK-HAND-DISCARD（しおまねきは切らない） | 同 `AttachFromDeckTest` |
| エナジーサポートの「とうめい」の控えのカードをトラッシュ | 実装済み・テスト済み | 実装上の判断（v0.45 のじりょくせんと同じ読み方） | 同 `test_energy_support_evaded_goes_to_discard` |
| エネルギーきゅうしゅう（「エネルギーカード」を最大 2 枚） | 実装済み・テスト済み（0 枚は HC7） | 印刷の文面 | 同 `EnergyAbsorptionTest` |
| ひのこ（RUL-ENERGY-DISCARD-ATTACKS の範囲）・10まんボルト（HC1） | 実装済み・テスト済み | kyuura の RUL-ENERGY-DISCARD-ATTACKS の再利用 | 同 `DiscardEnergyAttackTest` |
| もろばバサミ（次の相手の番、受けるワザのダメージは 8 段階で 2 倍） | 実装済み・テスト済み（トレーナーのダメージは TD1、特殊能力のダメージは DB1 で止める） | 印刷の文面と GR-2000-P321-DAMAGE-ORDER | 同 `DoubleEdgedTest` |
| `SEARCH_DECK`・`ATTACH_FROM_DECK` の選べるものの数を相手の観測に見せない | 実装済み・テスト済み | 見えない情報の扱い（意図した変更） | 同 `RegistrationTest.test_observation_tables`・tests/log_audit.py |
| 15 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は pcg-search.com の転記） | — |

## v0.76: 拡張パック以外の商品の、持続する効果・ワザの使用の制限を中心とするポケモン 24 枚

[persistent-attack-modifiers-v0.76.md](persistent-attack-modifiers-v0.76.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 24 枚（`pool_v0_76`。kyuura の `new_effect_needed` のポケモン）・ワザ 48・同じデータの 7 組（15 枚）の共有 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | test_persistent_attack_modifiers_v0_76.py `RegistrationTest` |
| 指定したワザの 2 倍・3 倍（きあいだめ・ウォーターパワー。p.321 の 2 段階） | 実装済み・テスト済み | 印刷の文面と GR-2000-P321-DAMAGE-ORDER（v0.35 の型） | 同 `MultiplyNextTurnTest` |
| 説明のあるワザを「30」にする（はずむ。とびのるのマヒのコインは残す） | 実装済み・テスト済み | 印刷の文面（v0.27 の型に `target_text`） | 同 `SetNextTurnWithEffectTest` |
| なきごえ（相手に与える効果。2 段階で −10。期限は次の相手の番の終わり） | 実装済み・テスト済み（控えへのダメージは NK5 で止める） | 印刷の文面と GR-2000-P321-DAMAGE-ORDER・GR-2000-P322-PERSISTENT-EFFECTS | 同 `GrowlTest` |
| ドわすれ・かなしばり（コインの「おもて」で選ぶ。選ぶのはワザを使ったプレイヤー） | 実装済み・テスト済み（「ワザをうけない」相手は HC3） | 印刷の文面（v0.35・v0.49 の型） | 同 `OpponentAttackLockTest` |
| きあいいっぱつ（1 枚のコインで、どつくの 2 倍か、どつくだけを使えない） | 実装済み・テスト済み | 印刷の文面 | 同 `FocusPunchTest` |
| にらみつける・しっぽをふる（コインの「おもて」で、発生源がバトル場にいる間ワザを使えない。最大HPの条件なし） | 実装済み・テスト済み（同じ番に発生源がもどる場面は SG1） | 印刷の文面（v0.40 の型） | 同 `LockWhileSourceActiveTest` |
| ガーディ IP2-026（とびかかる・ひのこ） | 実装済み・テスト済み | v0.75 のガーディと同じ登録（RUL-ENERGY-DISCARD-ATTACKS） | 同 `GrowlitheAndOthersTest` |
| まねるワザでの、次の自分の番の効果・ドわすれ・かなしばり | エンジンの未対応（`UNSUPPORTED_COPIED_ATTACK`。状態を変える前に拒否） | 既存の制限のまま | 同 `test_copied_effects_are_rejected_before_state_changes` |
| 24 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は pcg-search.com の転記） | — |

## v0.77: neo 期の拡張パックの対象化と、既存の効果の型で表せる 52 枚

[neo-existing-effects-v0.77.md](neo-existing-effects-v0.77.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 52 枚（`pool_v0_77`。neo1〜neo4。ポケモン 50・ワザ 77・トレーナー 2） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用。既存の効果の型） | test_neo_existing_effects_v0_77.py `RegistrationTest` |
| 前の版のカードと同じデータの 7 枚の共有 | 実装済み・テスト済み | 写しの日本語のゲーム用データが同じ | 同 `test_same_data_cards_share_one_registration` |
| 商品をまたぐ進化の系統（ポポッコ・ヌオー・キングドラ・オオタチ・ニョロボン）とポケモン育て屋さん | 実装済み・テスト済み | 名前の完全一致と段階（GR-2000-P310-EVOLUTION） | 同 `EvolutionLineTest` |
| にらみつける・ドわすれ・りゅうのたつまき・じしん・じたばた・かかとおとし・スピードスター・みずでっぽう | 実装済み・テスト済み（既存の型） | 印刷の文面と既存の型の記録 | 同 `LeerAndAmnesiaTest`・`TwisterTest`・`OtherRepresentativesTest` |
| スーパーポケモン回収・マサキの転送装置（neo1） | 実装済み・テスト済み（v0.73 の型と同じ値） | 印刷の文面 | 同 `ScoopUpAndTeleporterNeoTest`・`TrainerTest` |
| `CoinFlipDamage` の確かめが説明のコインの枚数を照らす | 実装済み・テスト済み（処理は変えていない） | 登録の照合 | 同 `test_parameters_are_the_cards_own` |
| neo を含む全対象（1,377）の未対応の数（全対象 499・neo 271・拡張パック以外 228） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `test_unsupported_counts_with_neo_in_scope` |
| ハガネール neo1-057（鋼が必要）・ベイビィ・アンノーン・ひかるポケモン・新しい特殊エネルギー | 未対応（今回の範囲の外） | — | — |
| 52 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は nazonobasho.com・ポケモンWiki の転記） | — |

## v0.78: 悪・鋼エネルギーと、「悪」「鋼」エネルギーを使うポケモン 8 枚

[darkness-metal-energy-v0.78.md](darkness-metal-energy-v0.78.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 特殊エネルギー 5 枚（悪エネルギー neo1-094・PRN-002・NIP2X-010、鋼エネルギー neo1-095・NIP1X-010） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | test_darkness_metal_energy_v0_78.py `RegistrationTest`・`UnitsAndPaymentTest` |
| ポケモン 8 枚・ワザ 16（新しい型 4・引数を加えた型 2） | 実装済み・テスト済み | 印刷の文面 | 同 `RegistrationTest`・`AttackEffectTest` |
| ワザのダメージの悪エネルギー（5 段階 +10。対戦ポケモンだけ）・鋼エネルギー（7 段階 -10、「鋼」でないなら 5 段階 -10） | 実装済み・テスト済み | GR-2000-P321-DAMAGE-ORDER・kyuura card_differences の neo1-095（日本語の範囲） | 同 `AttackDamageTest` |
| NIP1X-010 のワザでないダメージの -10（特殊能力・どく・トレーナー・スタジアム・特殊エネルギー・悪エネルギーのダメージ） | 実装済み・テスト済み（受けるダメージを変える特殊能力と順番で量が変わるなら MT1 で止める） | 印刷の文面（「ダメージを受けるとき」） | 同 `NonAttackDamageTest` |
| ポケモンチェックの悪エネルギー（10 ダメージ・ダメージカウンター 1 個。「悪」「わるい」は受けない） | 実装済み・テスト済み（DE1・ベンチガード・VS1・両方のきぜつ・SC1 で止める） | GR-2000-P323-POKEMON-CHECK・GR-2000-P320-COUNTER-MOVE | 同 `PokemonCheckTest` |
| 同じ名前 4 枚・基本エネルギーではない・PF3-009 のこうそくいどうを鋼エネルギーで払える | 実装済み・テスト済み | GR-2000-P308-SAME-NAME | 同 `test_same_name_limit_and_not_basic`・`test_pf3_skarmory_can_now_pay_metal` |
| 未対応の数（全対象 486・neo 263・拡張パック以外 223） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `test_unsupported_counts` |
| MT1（`UNRESOLVED_METAL_ENERGY_POWER_ORDER`）・DE1（`UNRESOLVED_DARKNESS_DAMAGE_RECEIVED_POWER`） | 裁定が未解決（止める） | 記録で決まらない | 同 `test_metal_and_received_power_order_is_unresolved`・`test_kabuto_armor_is_unresolved` |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は nazonobasho.com・ポケモンWiki・pcg-search.com の転記） | — |
| リサイクルエネルギー・ミラクルエネルギー・ベイビィ・ひかるポケモン・GD5-007／IP2-032 のウィンディ | 未対応（今回の範囲の外） | — | — |

## v0.79: v0.78 の共通処理の修正と、ポケモン 52 枚

[shared-checks-pokemon-reuse-v0.79.md](shared-checks-pokemon-reuse-v0.79.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ポケモンチェックの 1 と 2 のあいだのきぜつで、2 の問い合わせが変わる盤面（PK1。`UNRESOLVED_POKEMON_CHECK_MID_KNOCKOUT`） | 裁定が未解決（止める。変わらない盤面は v0.78 と同じ） | GR-2000-P323-POKEMON-CHECK の順番だけでは決まらない | test_shared_checks_pokemon_reuse_v0_79.py `MidCheckKnockoutTest` |
| DE1・KA1・RB4・EX1・TD1 を、鋼エネルギー（NIP1X-010）を含めた最終の量で比べる | 実装済み・テスト済み（どの読み方でも同じ量なら止めない。問いそのものは未解決のまま） | 印刷の文面（鋼エネルギーは説明のとおり当てはめる） | 同 `FinalAmountTest` |
| ポケモン 52 枚・ワザ 94（既存の型 81・組み合わせの型 11（13 のワザ）） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | 同 `RegistrationTest` と組み合わせごとのテスト |
| 持続する効果 `prevent_attack_damage`（ワザによるダメージだけを受けない。トレーナーのダメージは受ける） | 実装済み・テスト済み | 印刷の文面（neo1-036 のこうそくいどう） | 同 `PreventAttackDamageTest` |
| ワザの失敗のあとも処理する要素（メタルクラッシュの次の自分の番の使用の禁止） | 実装済み・テスト済み | 印刷の文面（PRN-014） | 同 `MetalCrushTest` |
| `CoinBonusDamageAndParalyze`・`DamageThenDiscardAllOnTails` の文面の確かめ（あやしいおどり・ファイヤーテールを受け付けない） | 実装済み・テスト済み | 印刷の文面 | 同 `test_wrong_reuses_are_rejected` |
| 未対応の数（全対象 434・neo 227・拡張パック以外 207） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `test_unsupported_counts` |
| 52 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は pcg-search.com・nazonobasho.com・ポケモンWiki の転記） | — |
| リサイクルエネルギー・ミラクルエネルギー・ベイビィ・ひかるポケモン・GD5-007／IP2-032 のウィンディ・NIP1X-004 | 未対応（今回の範囲の外） | — | — |

## v0.80: v0.79 の共通処理の修正（A・B）と、トレーナー 30 枚

[neo-trainer-components-v0.80.md](neo-trainer-components-v0.80.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| A: PK1 の確かめで、2 の前にバトル場に出しうる控えを出してから比べる（出し方のすべての組。対戦が終わりうる読み方も） | 実装済み・テスト済み（PK1 の裁定は未解決のまま） | GR-2000-P323-POKEMON-CHECK の順番だけでは決まらない | test_neo_trainer_components_v0_80.py `MidCheckReplacementTest` |
| B: ワザが失敗しても処理する要素を、失敗のコインが決める要素に数えない | 実装済み・テスト済み（「ダメージを受けない」相手は既存の `UNRESOLVED_PREVENTED_COIN_DAMAGE`。3 つの先読みの方法・両方のコインの面） | 印刷の文面（PRN-014） | 同 `FailureSurvivingElementTest` |
| エフェクトガード（相手のワザのダメージ以外の効果を受けない。コインの前の確かめでダメージと効果を別々に） | 実装済み・テスト済み（両方が無効なら既存の HC3） | 印刷の文面（ES2-033） | 同 `EffectGuardCoinTableTest` |
| 手札から出して使うことの禁止（ウツギはかせ・タイムカプセル・ポケモンギア。次の相手の番の終わりまで。スタジアム・ついているカードは止めない） | 実装済み・テスト済み | 印刷の文面 | 同 `HandTrainerLockTest` |
| 錯乱ジムで、手札から出して使うことの禁止を受けているプレイヤーがかわりに使う（TL1） | 裁定が未解決（使うを選ぶと止める） | 記録で決まらない | 同 `test_borrowing_under_a_hand_lock_is_tl1` |
| 退化スプレーHYPER（その番の進化の禁止 `EVOLUTION_BAN`） | 実装済み・テスト済み（ほかの効果で退化したポケモンの DV2 は未解決のまま） | 印刷の文面 | 同 `DevolutionSprayHyperTest` |
| トレーナー 30 枚（スタジアム 4 枚） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面（kyuura データの採用） | 同 `RegistrationTest` とカードごとのテスト |
| SRD1・UPZ1・UPZ2・TOP1・HY1・MK1・BP1・HF1 | 裁定が未解決（止める） | 記録で決まらない | 同 カードごとのテスト |
| 未対応の数（全対象 404・neo 202・拡張パック以外 202） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 30 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は nazonobasho.com・ポケモンWiki・pcg-search.com の転記） | — |
| ポケモンのどうぐ・ベイビィ・ひかるポケモン・リサイクルエネルギー・ミラクルエネルギー・GD5-007／IP2-032 のウィンディ・NIP1X-004 | 未対応（今回の範囲の外） | — | — |

## v0.81: ポケモンのどうぐ 11 枚・ピントレンズ・常にはたらくスタジアム 3 枚と、v0.80 の修正

[pokemon-tools-stadiums-v0.81.md](pokemon-tools-stadiums-v0.81.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 手札・山札の中身から選ぶ決定 7 種類の選べるものの数を、決めるプレイヤーでない人の観測に見せない（`HIDDEN_COUNT_KINDS`） | 実装済み・テスト済み | 見えない情報（v0.63 の形） | test_pokemon_tools_stadiums_v0_81.py `HiddenCountTest` |
| v0.80 の文書の誤り 3 点（エネルギーアークのコインの枚数・メタルクラッシュの比べ・SRD1 の条件）の訂正 | 直した（文書だけ） | v0.80 の実装とテスト | 同 `DocCorrectionTest` |
| ポケモンのどうぐの共通の処理（共通の文の 2 通りの書き方・1 匹に 1 枚まで・有効期限なし・つけられるポケモンがいなければ TR1） | 実装済み・テスト済み | 印刷の文面 | 同 `RegistrationTest`・`ToolCommonTest` |
| きのみ・おうごんのみ・きせきのみ（ポケモンチェックの 1） | 実装済み・テスト済み | 印刷の文面・GR-2000-P323-POKEMON-CHECK | 同 `BerryTest` |
| 悪エネルギーの効果ときのみの順番で結果が変わる（BY1） | 裁定が未解決（止める）。v0.254 から、悪エネルギーのダメージで、きのみの条件を満たすかだけが変わる場面は、実装解釈として悪エネルギーを先に処理し、その時点の場できのみの条件を判断する（[v0.254](pokemon-check-berry-order-v0.254.md)。途中で HP 以上になる場面・きのみが悪エネルギーの効果を変える場面・くろこげマーカー・きのみどうしの順番は止めるまま） | 記録で決まらない（v0.254 の場面は実装解釈） | 同 `test_darkness_energy_and_berry_order_stops_only_when_it_matters`・test_pokemon_check_berry_order_v0_254 |
| ふうせんのみ（「にげる」の数を 0。にげたらトラッシュ。ほかの増減とは CP2） | 実装済み・テスト済み | 印刷の文面 | 同 `BalloonAndBumpyTest` |
| こんらん状態でふうせんのみのあるポケモンの「にげる」（BB1） | 裁定が未解決（止める） | 記録で決まらない | 同 `test_confused_retreat_with_balloon_is_bb1` |
| きあいのハチマキ（きぜつの判定の窓。コインの「おもて」で残りHP 10） | 実装済み・テスト済み | 印刷の文面 | 同 `FocusBandTest` |
| きあいのハチマキのコインを投げる時点で結果が変わる（FB1） | 裁定が未解決（止める）。v0.203 から、同じワザのあとのマヒのコインの場面だけ、残りHPがなくなった時点でコインを投げる（実装解釈。[v0.203](focus-band-paralysis-coin-v0.203.md)） | 記録で決まらない（v0.203 の場面は利用者が選んだ読み方） | 同 `test_effect_after_damage_is_fb1`・test_focus_band_paralysis_coin_v0_203.py |
| はんげきのツメ（「ダメージを受けたとき」の効果の窓。ダメージカウンター 2 個。勝ち負けが変わるそろってのきぜつは C18） | 実装済み・テスト済み | 印刷の文面・GR-2000-P320-COUNTER-MOVE | 同 `CounterClawTest` |
| 学習装置（きぜつの判定の窓の任意の決定 `exp_all_energy`。v0.247 から、C18・W24・S37 の 2 匹のきぜつで学習装置の候補 1 件だけなら、この決定のあと同時のきぜつとして処理する。[v0.247](exp-all-both-ko-v0.247.md)。v0.248 から、同じ対戦ポケモンのきぜつに同じ持ち主の学習装置だけが 2 つ以上候補なら、持ち主が次に処理する学習装置を選ぶ決定 `exp_all_order`（プレイ用エンジンの実装解釈）のあと 1 つずつこの決定を出し、単独のきぜつと同時のきぜつで同じきぜつの処理に進む。[v0.248](multi-exp-all-v0.248.md)。v0.249 から、選べるものは基本エネルギーカードだけで、場のレインボーエネルギーは特殊エネルギーカードとして入れない（v0.248 までは選ぶと RB3 で止めた。カード文面とカード分類に基づく実装解釈。レインボーエネルギーだけなら決定を出さない。[v0.249](exp-all-basic-only-v0.249.md)）。v0.250 から、きぜつする対戦ポケモンの［でんせつのからだ］がはたらいていれば、学習装置の効果を受けないので、順番・つけ替えの決定を出さずにきぜつの処理に進む（v0.117〜v0.249 は選ぶと LB1 で止めた。カード文面に基づく実装解釈。[v0.250](exp-all-legend-body-v0.250.md)） | 実装済み・テスト済み | 印刷の文面 | 同 `ExpAllTest`・test_exp_all_both_ko_v0_247.py・test_multi_exp_all_v0_248.py・test_exp_all_basic_only_v0_249.py・test_exp_all_legend_body_v0_250.py |
| ピントレンズ（相手の対戦ポケモンへのワザのダメージで抵抗力を計算しない。使った番の終わりにトラッシュ） | 実装済み・テスト済み | 印刷の文面 | 同 `DamageStadiumAndLensTest` |
| マダツボミのとう（「無色」ポケモンのワザのダメージを 6 段階で -30。こんらんの 20 は既存の問いで止める） | 実装済み・テスト済み | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `DamageStadiumAndLensTest` |
| ロケット団のアジト（「わるい」ポケモンの最大HP + 20） | 実装済み・テスト済み | 印刷の文面 | 同 `test_hideout_raises_max_hp_of_dark_pokemon` |
| でこぼこジム（たねポケモンの「にげる」の数 + 1） | 実装済み・テスト済み | 印刷の文面 | 同 `test_bumpy_gym_adds_one_to_basic_only` |
| 未対応の数（全対象 389・neo 191・拡張パック以外 198） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 15 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（kyuura の日本語の文面は nazonobasho.com・ポケモンWiki・pcg-search.com の転記） | — |
| ベイビィ・ひかるポケモン・リサイクルエネルギー・ミラクルエネルギー・GD5-007／IP2-032 のウィンディ・NIP1X-004 | 未対応（今回の範囲の外） | — | — |

## v0.81a: 回復したあとの場での判断と、最大HPの到達しうる組み合わせの修正

[berry-maxhp-fixes-v0.81a.md](berry-maxhp-fixes-v0.81a.md)。新しいカードはない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ポケモンチェックの 1 の悪エネルギーの効果・きのみを、決まらない順番の読み方ごとに、処理する時点の場で判断する（A: 回復で［へんしん］がもどって対象が変わる → BY1） | 直した・テスト済み | GR-2000-P323-POKEMON-CHECK・印刷の文面 | test_berry_maxhp_fixes_v0_81a.py `DarknessTargetAfterCureTest` |
| 2 の「どく」の KA1 を 1 のあとの場で判断する（B: 回復でかがくへんかガスがもどる）・ちがうポケモンの効果どうしも BY1 で比べる | 直した・テスト済み | 同 | 同 `GasReturnsAfterCureTest` |
| きのみの回復で最大HPがのっているダメージ以下に下がる（C）を、状態を変える前に MH1 で止める | 直した・テスト済み | v0.48 の MH1 | 同 `MaxHpDropAfterCureTest` |
| 最大HPを決まった数にする効果と大きくする効果が同時にはたらく（MH2。v0.81 は `RuntimeError`） | 裁定が未解決（止める） | 記録で決まらない | 同 `HideoutAndGrowTest`・`HideoutAndGrowOtherPathsTest` |
| ログの監査の観測と照らす最大HPに、ロケット団のアジトの + 20 | 直した・テスト済み | 印刷の文面 | 同 `LogAuditHideoutTest` |
| BY1・KA1・MH1・PK1・DE1・SC1 の問いそのもの | 裁定が未解決（止める。変えていない） | 記録で決まらない | 前の版のテスト |

## v0.82: 場からトラッシュに置かれたエネルギーカードの共通の処理と、リサイクルエネルギー・エコロジム・ポケモン 18 枚

[energy-discard-return-v0.82.md](energy-discard-return-v0.82.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| きのみどうしで、回復でかがくへんかガス・［へんしん］がもどってほかのポケモンの問い合わせが変わる場合も、並べ方を比べて BY1（v0.81a の修正の漏れ） | 直した・テスト済み | v0.81a の BY1・MH1 | test_berry_order_v0_82.py `BerryVersusBerryOrderTest` |
| 比べるきのみが 3 つより多い場（`UNSUPPORTED_BERRY_ORDER_LIMIT`） | 未対応（エンジンの制限。止める） | — | 同 `test_too_many_interacting_berries_halt_as_unsupported` |
| 場のエネルギーカードをトラッシュに置くすべての経路の共通の処理（原因・使ったプレイヤーの記録、置いたあとのもどし） | 実装済み・テスト済み | 印刷の文面 | test_energy_discard_return_v0_82.py `RecycleEnergyTest`・`EcogymTest` |
| リサイクルエネルギー（「無色」1 個。どの原因でも場からトラッシュに置かれたら持ち主の手札へ。ポケモンタワーで消えない） | 実装済み・テスト済み | 印刷の文面（日本語の説明） | 同 `RecycleEnergyTest` |
| エコロジム（相手のワザ・特殊能力・トレーナーでトラッシュされた「無色」以外のエネルギーカード。きぜつ・にげる・自分の効果は当たらない） | 実装済み・テスト済み | 印刷の文面・GR-2000-P323-KNOCKOUT | 同 `EcogymTest` |
| エコロジムで［へんしん］のメタモンの無色の特殊エネルギー（TE2） | 裁定が未解決（止める） | v0.58 の TE2 | 同 `test_transformed_ditto_colorless_special_energy_is_te2` |
| ひかるリザードンのルール文（そのカードの名前のデッキの上限 1 枚） | 実装済み・テスト済み | 印刷の文面 | 同 `ShiningCharizardDeckTest` |
| ポケモン 18 枚のワザ 33（同じデータの 3 組 7 枚は同じ登録の値） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面 | 同 `RegistrationTest`・`SparkTest` ほか |
| `DiscardEnergyThenDamage`・`DiscardAllThenCoinDamage`・`DamageThenMoveOneEnergyToBench` の確かめを全文で照らす | 直した・テスト済み | 印刷の文面 | 同 `TightenedChecksTest` |
| 未対応の数（全対象 369・neo 182・拡張パック以外 187） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 20 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| ベイビィ・ほかのひかるポケモン・ミラクルエネルギー・GD5-007／IP2-032 のウィンディ・NIP1X-004 | 未対応（今回の範囲の外） | — | — |

## v0.83: エコロジムとリサイクルエネルギーの不要な TE2 の修正と、ひかるポケモン 10 枚・やさしいポケモン 7 枚・ギャロップ

[shining-gentle-pokemon-v0.83.md](shining-gentle-pokemon-v0.83.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| エコロジムの場で、リサイクルエネルギーなら［へんしん］のメタモンについていても TE2 で止めない（結果が変わるカードだけ止める。選ばせる決定では選べるが選ぶと止める） | 直した・テスト済み | v0.82 の共通の処理・v0.58 の TE2 | test_shining_gentle_v0_83.py `EcogymRecycleTe2Test` |
| 無色2個エネルギー（リサイクルエネルギーでない無色の特殊エネルギー）のエコロジムの TE2 | 裁定が未解決（止める） | v0.58 の TE2 | 同 `test_dce_alone_is_still_te2` |
| ひかるポケモン 10 枚のルール文（名前ごとにデッキに 1 枚まで） | 実装済み・テスト済み | 印刷の文面 | 同 `ShiningDeckLimitTest` |
| 「おたがいのプレイヤーは、それぞれ、…」のワザの共通の進み方（それぞれ自分が決める。見えない情報・選べるものの数を漏らさない） | 実装済み・テスト済み | 印刷の文面 | 同 `EachPlayerDrawTest`・`RecoveryFromDiscardTest`・`WebbingTest` |
| その順番（ワザを使ったプレイヤー → 相手） | 実装上の順番（研究の論点） | 説明は順番を書かない | 同 |
| リフレクトシールド（持続する効果 `reflect_shield`。20 はダメージの要素のあとの窓） | 実装済み・テスト済み | 印刷の文面・CR-COUNTERATTACK-TIMING | 同 `ShiningMewtwoTest` |
| RS1（20 を与えるまでにダメージを与えたポケモンのダメージが変わる）・LT1（山札の上 3 枚を見るワザで山札が 3 枚より少ない） | 裁定が未解決（止める） | — | 同 `BoundaryTest`・`WebbingTest` |
| ポケモン 18 枚のワザ 33（同じデータの 2 組は同じ登録の値） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面 | 同 `RegistryTest` ほか |
| 未対応の数（全対象 351・neo 167・拡張パック以外 184） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistryTest` |
| 18 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| ベイビィ・ほかのひかるポケモン・ほかのやさしいポケモン・ミラクルエネルギー・GD5-007／IP2-032 のウィンディ | 未対応（今回の範囲の外） | — | — |

## v0.84: リフレクトシールド・みずかきの修正と、やさしいポケモン 12 枚・ポケモン育て屋夫婦

[light-powers-evolution-v0.84.md](light-powers-evolution-v0.84.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| リフレクトシールドの「おもて」の 20 を、ワザの途中の決定・状態の保存（複製・deepcopy・pickle）をまたいで運ぶ（A1） | 直した・テスト済み | v0.34 の送る効果の持ち方（決定の続きの情報） | test_light_powers_evolution_v0_84.py `ReflectShieldCarryTest` |
| リフレクトシールドと、かげぶんしん・「とうめい」が同じポケモンに重なる（RF1。状態を変える前・コインの前に止める）（A2） | 裁定が未解決（止める） | — | 同 `ReflectShieldOverlapTest` |
| みずかき・おくりもの・しんかのうた・ポケモン育て屋夫婦は、見えない山札の中身で決定の有無・数を変えない（A3） | 直した・テスト済み | — | 同 `FlipperStrokeLeakTest`・`GiftTest`・`EvolutionSongTest`・`BreederCoupleTest` |
| ポケモン育て屋夫婦（選んだポケモンごとのコイン・直接進化する進化カードをさがす・同じカードを 2 度選ばない・いつも切る） | 実装済み・テスト済み | 印刷の文面 | 同 `BreederCoupleTest` |
| きらめきタッチ・こおりのはしら・パルスガード・ひかりのはどう（持続する効果 4 種類） | 実装済み・テスト済み | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `GlitterTouchTest`・`ProtectionTest` |
| むかえび・やまにかえす・バブルジャンプ・つきくずす・てんしのキッス・やさしいほのお・やさしいキック・せいけんづき・サンダーニードル | 実装済み・テスト済み | 印刷の文面 | 同 `WelcomeFireTest` ほか |
| バブルジャンプの「効果はすべてなくなる」をダメージ以外の効果と読む | 実装上の読み方 | 説明の「ダメージ以外の効果」の使い方 | 同 `BubbleJumpTest` |
| ［おいはらう］・［ふかふかなからだ］・［たすけだす］（ベンチで進化させたときだけ）・［おくりもの］ | 実装済み・テスト済み | 印刷の文面 | 同 `DriveOffTest`・`FluffyWoolTest`・`TagTeamTest`・`GiftTest` |
| しんかのうた（おたがいのプレイヤーが自分のポケモンを山札のカードで進化させる。進化の制限は通常どおり） | 実装済み・テスト済み | 印刷の文面・GR-2000-P310-EVOLUTION | 同 `EvolutionSongTest` |
| おたがいのプレイヤーの順番（ワザを使ったプレイヤー → 相手） | 実装上の順番（研究の論点） | 説明は順番を書かない | 同 |
| ［きせきのかぜ］（場の特殊エネルギーを「無色」1 個にして効果をなくす。特殊エネルギーの効果を問い合わせる 1 か所で答える） | 実装済み・テスト済み | 印刷の文面 | 同 `MiraculousWindTest` |
| WD1（［エネエネ］のカード）・WD2（エナジーバーンの特殊エネルギー） | 裁定が未解決（止める） | — | 同 |
| ポケモン 12 枚のワザ 19・特殊能力 5・トレーナー 1 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面 | 同 `RegistryTest` |
| 未対応の数（全対象 338・neo 154・拡張パック以外 184） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistryTest` |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| ベイビィ・わるいバンギラス・ファイヤー ES2-005／QSG-055・怪電波マシーン・ミラクルエネルギー・アンノーン・GD5-007／IP2-032 のウィンディ | 未対応（今回の範囲の外） | — | — |

## v0.163: 合法手 API の準備の操作とホストの操作（U7-2）

[legal-actions-u7-2.md](legal-actions-u7-2.md)。U7 全体の部分実装（番の候補は番を終えるだけ）。エンジンの処理（`engine.py`・`resolution/`・観測・アダプタ）は変えていない。規約集合の ID・版・中身・照合値は同じ。採用は U7-2 だけ（ADOPT-U7-2）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 初期配置（2 段。化石・人形は区分つき） | 実装した（complete） | 3 章 | tests/test_legal_actions_u7_2.py |
| 切り直しの補償の引く枚数 | 実装した（complete） | 3 章 | 同上 |
| ホストの入口（ジャンケンの結果・延長戦の開始） | 実装した | 2・3 章 | 同上 |
| 番の通常の操作（12 種類） | 未実装（対応しない種類として示す） | U7-3 以後 | — |

## v0.162: U7 の決定の入力の監査

[legal-actions-decision-audit.md](legal-actions-decision-audit.md)。操作の種類は増やしていない。エンジンの処理（`engine.py`・`resolution/`・観測・アダプタ）は変えていない。規約集合の ID・版・中身・照合値は同じ。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 決定 39 種類の情報境界（出し方ごと） | 確かめた（A 38・B 1。不具合なし） | 1〜4 章 | tests/test_legal_actions_decision_audit.py |
| 39 種類の答えの並び（意味がある 6・意味がない 8・1 以下 25） | 確かめた | 3.1 節 | 同上 |
| 決定を出す箇所の一覧とコードの走査の照らし（--check） | 加えた | 4 章 | 同上 |
| 39 種類の外の答えの並び（12 種類） | 未確認（順不同と称さない） | 6 章 | — |

## v0.161: U7-1 の補完

[legal-actions-u7-1.md](legal-actions-u7-1.md) 9 章。操作の種類は増やしていない。エンジンの処理（`engine.py`・`resolution/`・観測・アダプタ）は変えていない。規約集合の ID・版・中身・照合値は同じ。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 決定の選べるものの情報境界（種類ごと）。未確認の種類・見えないカードの場面は入力を返さない | 直した（v0.160 は数を返していた） | 9.2 節 | tests/test_legal_actions_u7_1.py |
| `energy_drain_discard`・`exp_all_energy`・`magma_pool_energy` | 確かめた | 9.1 節 | 同上 |
| 答えの並びの意味（`arrange_deck_top` は意味がある。ほかは未確認） | 分類した | 9.3 節 | 同上 |
| coverage（`scope_kinds`・`empty_reason`・決定の回答者を先に） | 直した | 9.4 節 | 同上 |
| 返す値の写し・`from_state`・状態の所有権の契約 | 直した・記録した | 5 章 | 同上 |

## v0.160: 合法手 API の最小の実装（U7-1）

[legal-actions-u7-1.md](legal-actions-u7-1.md)。U7-1 の実装で、U7 全体の部分実装。エンジンの処理（`engine.py`・`resolution/`・観測・アダプタ）は変えていない。規約集合の ID・版・中身・照合値は同じ。採用は U7-1 と方針だけ（ADOPT-U7-1）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 決定への回答（サイドを取る・バトル場に出す・ほかの決定）の候補・入力・送信 | 実装した（complete） | 3 章 | tests/test_legal_actions_u7_1.py |
| 番を終える操作の候補・送信 | 実装した（main は partial） | 3 章 | 同上 |
| 準備・ワザ・トレーナー・パワーなどの通常の番の操作・ホストの操作の入口 | 未実装（対応しない種類として示す） | U7-2 以後 | 同上 |
| D-U7-DECISION-UID（決定の選べるものの uid） | コードを読んで確かめた（3 種類は未確認。実行時の確かめあり） | 2 章 | 同上 |

## v0.159: U1〜U6 の総合検証

[integration-verification-v0.159.md](integration-verification-v0.159.md)。機能は加えていない。エンジンの処理（`engine.py`・`resolution/`・観測）は変えていない。規約集合の ID・版・中身・照合値は同じ。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| `save_snapshot` の誤りの優先（状態を保存できなければ `origin`・`label` の形によらず `SnapshotSaveError`） | 直した | 2 章 | tests/test_integration_u1_u6_v0_159.py |
| 閲覧用記録の構造の検証が、接続用確認値・スナップショットの形式の鍵を入ってはいけない項目として拒む | 直した | 2 章 | 同上 |
| v0.158 の文書の旧記録の扱い（過去の実装で作った記録は実装の識別で unsupported） | 文書を訂正した | 2 章 | 同上 |
| 検証者用のモジュールが `behavior_digest` の側に入る分け方 | 変えていない（利用者の判断） | 2 章 | — |

## v0.158: 完全な再現用記録とスナップショットの接続（U6 の S5）

[state-snapshot-v0.158.md](state-snapshot-v0.158.md)。エンジンの処理は変えていない（新しいモジュール `kyuura_engine/snapshot_replay.py`、`snapshot.py` の接続用確認値、`replay_record.py` の任意の拡張、`replay_run.py` の処理の分割だけ）。規約集合の ID・版・中身・照合値は同じ。採用は S5 の契約（[仕様](state-snapshot-design.md)・[実装計画](state-snapshot-implementation-plan.md)の `ADOPT-U6-S5`）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| U6 の実装の状態の記録（部分の単位ごとの状態と全体の状態）・v0.157 の監査の記録の訂正 | 実装済み | 1 章 | tests/test_state_snapshot_design.py・tests/test_diagnostics_replay_api_design.py |
| 接続位置と記録の識別（`RecordPosition`・`record_identity`） | 実装済み | 3 章 | tests/test_snapshot_replay_v0_158.py |
| 接続の確かめ（構造・対応・位置・復元・初期の条件・確認値・保存する全項目）と残りの行の照合（`replay_from_snapshot`） | 実装済み | 4・6 章 | 同上 |
| 接続用確認値（`kyuura-snapshot-state-sha256/1`）と記録の任意の拡張（`connection_checks`）・U4 の照合 | 実装済み | 5 章 | 同上 |
| ReplayCollector の途中開始・記録の継ぎ足し・閲覧用記録の開始前の知識の復元・異なる規約集合での再開・合法手の一覧（U7） | 未実装 | 9 章 | — |

## v0.157: 状態スナップショット（U6 の S1〜S4・S6）

[state-snapshot-v0.157.md](state-snapshot-v0.157.md)。エンジンの処理は変えていない（新しいモジュール `kyuura_engine/snapshot.py` だけ）。規約集合の ID・版・中身・照合値は同じ。採用は判断事項 6 件と S1〜S4・S6 の実装（[仕様](state-snapshot-design.md)・[実装計画](state-snapshot-implementation-plan.md)の `ADOPT-U6-IMPL`）。v0.156 は仕様だけの作業で、版は 0.155.0 のままだった。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 仕様の訂正（分類の数の集計・カードの uid を値で保存） | 実装済み | 1 章・仕様 4 章 | tests/test_state_snapshot_design.py |
| 型の対応表と書き出し（`save_snapshot`。保存の境界・登録・表せない値の拒否） | 実装済み | 3・4 章 | tests/test_state_snapshot_v0_157.py |
| 安全な読み取り・対応の確かめ・組み立て・整合の確かめ（`restore_snapshot`・結果 6 種類） | 実装済み | 4 章 | 同上 |
| 保存・復元のあとの継続の一致（3 つの規約集合・F1〜F9） | 実装済み | 5・6 章 | 同上 |
| 最小のホストへの接続（`RestoredGame`） | 実装済み | 7 章 | 同上 |
| 完全な記録の途中から再開して U4 で照らす（S5。v0.158 で実装）・合法手の一覧（U7） | 未実装 | 9 章 | — |

## v0.155: 閲覧用記録（U5）

[view-record-v0.155.md](view-record-v0.155.md)。エンジンの処理は変えていない（`state.py` の注釈の訂正だけ）。規約集合の ID・版・中身・照合値は同じ。採用は U5 と方針だけ（[仕様案](diagnostics-replay-api-design.md)の採用の記録）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 閲覧用記録の収集（`ViewHost`・`ViewRecorder`。閲覧者を固定・拒否は本人だけ・過去の項目を固定） | 実装済み | 2〜6 章 | tests/test_view_record_v0_155.py |
| 完全な記録からの変換（U4 の検証つきの再実行） | 実装済み | 4 章 | 同上 |
| 閲覧用記録の JSON の読み書きと構造の検証 | 実装済み | 7 章 | 同上 |
| JSON の保存・復元（U6）・合法手の一覧（U7） | 未実装 | 11 章 | — |

## v0.154: 完全な再現用記録からの再実行と確認値の照合（U4）

[replay-run-v0.154.md](replay-run-v0.154.md)。エンジンの処理は変えていない。規約集合の ID・版・中身・照合値は同じ。承認は U4 の実装と限定検証の範囲だけ（[仕様案](diagnostics-replay-api-design.md)の採用の記録）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 記録の再実行と確認値の照合（`replay_run.replay`。seq の順・最初の不一致） | 実装済み | 2〜4 章 | tests/test_replay_run_v0_154.py |
| 確認値の範囲の確かめ直し（`pending_moves` を境界ごとに確かめる） | 実装済み | 5 章 | 同上 |
| 閲覧用記録（U5）・状態の復元（U6）・合法手の一覧（U7）・異なる版と規約集合の比べ | 未実装 | 12 章 | — |

## v0.153: 完全な再現用記録の収集・読み書き・構造の検証（U3）

[replay-record-v0.153.md](replay-record-v0.153.md)。エンジンの処理は変えていない。規約集合の ID・版・中身・照合値は同じ。採用は U3 と 4 つの方針だけ（[仕様案](diagnostics-replay-api-design.md)の採用の記録）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 記録の収集（`ReplayCollector`。開始から一体で記録・拒否は任意・失敗で停止） | 実装済み | 2 章 | tests/test_replay_record_v0_153.py |
| 記録の形式（`kyuura_replay_format` 1）・確認値（受理ごとの状態と乱数）・実装と環境の識別 | 実装済み | 3・4 章 | 同上 |
| 記録の JSON の読み書きと構造の検証（不正・矛盾・途中切れ・非対応の区別） | 実装済み | 5 章 | 同上 |
| 記録の再実行と確認値の照合（U4）・閲覧用記録・状態の復元 | 未実装 | 9 章 | — |

## v0.152: 診断の型と情報境界・コマンド実行結果のアダプタ（U1・U2）

[diagnostics-adapter-v0.152.md](diagnostics-adapter-v0.152.md)。エンジンの処理（受理の条件・状態・乱数・ログ・観測）は変えていない。規約集合の ID・版・中身・照合値は同じ。採用は U1・U2 と 6 つの方針だけ（[仕様案](diagnostics-replay-api-design.md)の採用の記録）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| コマンド実行結果のアダプタ（`adapter.submit`・`start_game`・`HostedGame`。結果と状態の区別・次の操作の種類・続けられるか） | 実装済み | 2 章 | tests/test_diagnostics_adapter_v0_152.py |
| 診断のコード表（台帳の停止コードと台帳の外のコード。表にないコードは対応漏れ）と決まった文 | 実装済み | 3 章 | 同上・scripts/build_diagnostic_catalog.py --check |
| 見る人ごとの結果（本人・相手と観戦者）と検証者用の記録の分離 | 実装済み | 4 章 | 同上 |
| 対戦記録の収集・再現・JSON の状態の読み込み・合法手の一覧 | 未実装（仕様案のまま） | 7 章 | — |

## v0.151: 山札をさがす前の研究上の停止（RB2・FC1）が実際の山札を読む情報漏れの修正（両モード共通）

[deck-search-stop-oracles-v0.151.md](deck-search-stop-oracles-v0.151.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。研究上の問い（FC1・RB2）は決めていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 山札からつける 7 つのワザの RB2 を、山札にあるかもしれないカード（うらのサイド・持ち主に見えない置いておくカードを含む）で宣言の前に決める（理由の文は決まった文）（PSP-DECK-SEARCH-STOP-ORACLES） | 修正（保守的に止める場合が増えた） | 2・3・6 章 | tests/test_deck_search_stop_oracles_v0_151.py |
| ゆうでん・はらだいこの宣言の前、てじなの段階 1 の答えの FC1（ゆうでんは RB2 も）を、配分を読まない下限で決める | 修正（保守的に止める場合が増えた） | 2・3・6 章 | 同上・test_deck_search_decision_presence_v0_150 `SeparateStopOracleTest` |
| 道具の予期した停止とてじなの方策を、エンジンと同じ配分を読まない条件にした | 修正 | 4 章 | test_variable_coins_search_attachments_v0_113 など |

## v0.150: 山札をさがす効果の決定の有無による情報漏れの修正（両モード共通）

[deck-search-decision-presence-v0.150.md](deck-search-decision-presence-v0.150.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。研究上の問い（FC1・RB2・HC7 など）は決めていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ベンチに出す・見せて手札に加える・山札からつけるワザと［うか］は、山札にカードがあれば選べるカードがなくても決定を出す（必ず選ぶ説明は 0〜0、「てよい」は 0〜1 のまま。「てよい」の 0 枚の答えのログは選ばなかったときと同じで、理由は本人だけ）（PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS） | 修正（決定が 1 つ増える場合がある） | 2・3 章 | tests/test_deck_search_decision_presence_v0_150.py・test_optional_deck_evolution_presence_v0_149 `OtherDecisionPresenceNoLeakTest` |
| ［おたけび］のミラクルエネルギーの確かめ（v0.149 の未確認事項） | 調べた範囲で問題なし（双子で確認） | 5.1 節 | 同 `HowlMiracleEnergyTwinTest` |
| 山札をさがす前の RB2・FC1 が実際の山札を読む（ひなたぼっこ・はらだいこ・てじななど。PSP-DECK-SEARCH-STOP-ORACLES） | 未修正（記録だけ）。v0.151 で修正 | 6 章 | 同 `SeparateStopOracleTest`（expectedFailure） |

## v0.149: 任意の山札進化の決定の有無と、秘密領域の候補集合の情報漏れの修正（両モード共通）

[optional-deck-evolution-presence-v0.149.md](optional-deck-evolution-presence-v0.149.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。研究上の問い（FV1・RB1・NB1 など）は決めていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| たきのぼりしんか・つきのちからは、山札にカードがあれば選べる進化カードがなくても決定を出す（たきのぼりしんかの 0 枚の答えのログは `evolve_from_deck_declined`。理由は本人だけ）（PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE） | 修正（決定が 1 つ増える場合がある） | 2 章 | tests/test_optional_deck_evolution_presence_v0_149.py・test_attack_deck_evolution_preflight_v0_148 `DecisionPresenceNoLeakTest` |
| 熱血!・マスターボール neo・［おたけび］・`hidden_deck_pool` の候補集合を、持ち主に見えない置いておくカードを含む山札にあるかもしれないカードにする（PSP-HIDDEN-SET-ASIDE-DECK-POOL） | 修正（保守的な制限が増え、おもてのサイドだけでは止めない） | 3・4 章 | 同 `HiddenSetAsideTwinTest`・`SetAsideBoundaryTest` |
| おつかい・［うか］の決定の有無（PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS） | 未修正（記録だけ）。v0.150 で修正 | 6.6 節 | 同 `RemainingDecisionPresenceLeakTest`（expectedFailure） |

## v0.148: ワザの宣言の前の先読みによる山札の情報漏れの修正（両モード共通）

[attack-deck-evolution-preflight-v0.148.md](attack-deck-evolution-preflight-v0.148.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。研究上の問い（DV2・GV1・H1・PW4・NB2）は決めていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 山札から進化カードを重ねるワザ（たきのぼりしんか・つきのちから・からやぶりしんか・ひざしをあびる・ばくれつしんか・しんかのほうし・しんかのうた）の、山札を見る前の確かめ（宣言の前の先読み）を、山札にあるかもしれないカード（`searchable_deck_cards`）と配分を読まない下限（`deck_choice_may_only_stop`）で決める（PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE） | 修正（保守的な制限が増えた） | 3 章・6 章 | tests/test_attack_deck_evolution_preflight_v0_148.py |
| ［うか］の GV1・H1（v0.147 で未確認） | 安全を確認（構築盤面） | 4 章・5 章 | 同 `PowerCocoonTest` |
| 任意の山札からの進化の、受理のあとの決定の有無（PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE） | 未修正（記録だけ）。v0.149 で修正 | 6.3 節 | 同 `RemainingDecisionPresenceLeakTest`（expectedFailure） |

## v0.147: 秘密の山札の内容で使う前の受理・拒否・理由が変わる処理の修正（両モード共通）

[deck-content-prechecks-v0.147.md](deck-content-prechecks-v0.147.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。研究上の問い（PW3・DV2・GV1・RB2・GG1・H1）は決めていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 使う前の確かめの山札の中身を読む 8 クラス（しんかのひかり・てしたをよぶ・［うか］・［ボスをよぶ］・ファイヤーブースト・［INCREASE］・［FIND］・［JOIN］・［YIELD］・［GIVE］）を、配分を読まない下限（`deck_lower_bound_where`）と山札にあるかもしれないカード（`possible_deck_cards`）で確かめる（PSP-INCREASE-ENTRY-PW3-ORACLE・PSP-COCOON-DV2-ORACLE・PSP-POWER-PRECHECK-DECK-ORACLE） | 実装済み・テスト済み（構築盤面） | 2・3 章 | test_deck_content_prechecks_v0_147 |
| ワザの宣言の前の先読みが山札の組で DV2・GV1 を確かめる漏れ（PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE） | 未修正（記録だけ）。v0.148 で修正 | 4 章 | 同 `RemainingAttackLeakTest`（v0.148 で回帰テストに替えた） |

## v0.146: 比較の記録の規約集合・キョウの忍者ジムの情報漏れの修正・PO の集合の境界の検証

[play-set-verification-v0.146.md](play-set-verification-v0.146.md)。新しい続行規約は採用していない。既存の集合の ID・版・中身・照合値は同じ。エンジンの状態の書き出しの形式は 35 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 1 歩ごとの比較の道具の記録の形式 2（見出しの規約集合・歩ごとの集合の指紋・集合の不一致の拒否・集合間の比較の明示・形式 1 の記録の扱い） | 実装済み・テスト済み（道具） | 2 章 | test_lockstep_conventions_v0_146 |
| 対戦の道具の監査のやり直しで規約集合も確かめる | 実装済み・テスト済み（道具） | 2.4 節 | 同 `ToolReplayTest` |
| キョウの忍者ジムの使う前の確かめを配分を読まない下限で行う（PSP-NJ1-NINJA-GYM-ORACLE。両モード共通。NJ1 の研究上の問いは未解決） | 実装済み・テスト済み | 3 章 | test_ninja_gym_oracle_v0_146・test_remaining_stadiums_v0_74 |
| PO の集合の境界・組み合わせ（特殊などく 30・複数の発生源・へんしん・続けたあとの停止・保存と復元・延長戦） | テスト済み（構築盤面。PO の実装は変えていない） | 4 章 | test_po_boundaries_v0_146 |

## v0.145: ［ポイズンミスト］とどくの量の続行規約 3 件（開発用の部分的な集合 CS-KYUURA-PLAY-PO@1）

[poison-mist-play-po-v0.145.md](poison-mist-play-po-v0.145.md)。利用者の採用（2026-11-05）。公式の裁定・kyuura の研究上の解決ではない（PO1〜PO3 は未解決のまま）。書き出しの形式は 35 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 集合 CS-KYUURA-PLAY-PO@1（development・halts_at_undecided。今の挙動の 12 件・S2a の 5 規約・PO の 3 規約） | 実装済み・テスト済み | 2 章 | test_poison_mist_play_po_v0_145 `RegistrationTest` |
| PC-POISON-AMOUNT-ORDER@1（PO1: 性質 → ［ポイズンミスト］→ 鋼エネルギー） | 実装済み・テスト済み（続行側だけ） | 3.1 節 | 同 `ContinuationTest` |
| PC-POISON-MIST-TARGETS@1（PO2: 時点でどく状態のすべてのポケモン） | 実装済み・テスト済み（続行側だけ） | 3.2 節 | 同 `ContinuationTest` |
| PC-POISON-MIST-SOURCE-LEFT@1（PO3 の #source-left: 発生源が場をはなれた記録は当てはめない。記録ごと） | 実装済み・テスト済み（続行側だけ） | 3.3 節・4 章 | 同 `ContinuationTest`・`MultipleSourcesTest` |
| PO3 の #power-lost（発生源が場にいるまま力が消えた記録） | 未決（どの集合でも止める） | 3.3 節 | 同 `UnchangedStopsTest` |
| 厳密側・S2a の集合の PO1〜PO3 の停止 | 変えていない | 1 章 | 同 `UnchangedStopsTest`・lockstep（10 章） |

## v0.144: ポケモンチェックの SC2 の状態の整合の修正

[sc2-integrity-fix-v0.144.md](sc2-integrity-fix-v0.144.md)。両モード共通の不具合の修正（技術的な安全対策。SC2 の答えは決めない）。書き出しの形式は 35 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ポケモンチェックのどくでガスの発生源がきぜつし、残りHP「10」の［ずらかる］の力がもどる盤面を、ダメージの前に UNRESOLVED_SCRAM_POWER_RESTORED で止める（両方の集合） | 修正済み・テスト済み（構築の盤面。合法な操作の列では再現していない） | 2〜5 章 | test_sc2_integrity_v0_144 |
| くろこげマーカーの「うら」で同じ盤面になる組を、コインの前に止める | 修正済み・テスト済み | 5 章 | 同 `BoundaryTest` |
| ［ポイズンミスト］とどくの量（PO1〜PO3）の続行規約 | 仕様案だけ（proposal・未承認。登録・有効化していない） | [poison-mist-play-policy-spec.md](poison-mist-play-policy-spec.md) | test_poison_mist_play_policy_spec（仕様案の確かめ） |
| lockstep の記録の規約集合 | 技術課題として記録（形式は変えていない） | 9 章 | — |

## v0.143: S2a の続行規約 5 件（開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1）

[play-policy-s2a-v0.143.md](play-policy-s2a-v0.143.md)。利用者の採用（2026-11-04。続行側の集合の規約で、公式の裁定・研究上の解決ではない）。省略したときの集合 `CS-KYUURA-CURRENT@1` の中身・
挙動は変えていない（旧バッチ・lockstep で基点と同じ）。続行側の集合は 5 規約の場面のほかでは今の停止コードで止まる（完成したプレイ用の集合ではない）。書き出しの形式は 35 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 続行規約 5 件・集合 `CS-KYUURA-PLAY-S2A@1` の登録（固定の照合値・場面・未実装・重なりの確かめ） | 実装済み・テスト済み | 2 章 | test_play_policy_s2a_v0_143 `RegistrationTest` |
| 切り直しの補償（両方 → 片方。最初の対戦・延長戦の区間） | 続行側で実装済み・テスト済み（厳密側は今のまま止める） | 4.1 節 | 同 `MulliganCompensationTest`・`SuddenDeathSegmentTest` |
| 化石・人形の初手（切り直す・配置は NOT_BASIC_POKEMON） | 続行側で実装済み・テスト済み | 4.2 節 | 同 `PlayAsPokemonTest` |
| ポケモンチェックの両側コイン（ねむり・くろこげマーカー） | 続行側で実装済み・テスト済み（両方のくろこげマーカーは構築の盤面だけ） | 4.3 節 | 同 `SideOrderTest` |
| コインで決まる枚数の不足（DU1・TW1。あるだけ） | 続行側で実装済み・テスト済み | 4.4 節 | 同 `CoinCountShortTest` |
| ポケモンチェックでのきぜつ判定（PK1） | 続行側で実装済み・テスト済み（きぜつの処理で TK1・SC2 などになる場面は保守的に止める。構築の盤面だけ） | 4.5 節 | 同 `KnockOutPointTest` |
| 規約を当てた記録 `convention_applied` と監査 | 実装済み・テスト済み | 3 章・6 章 | 同 `PersistenceTest`・log_audit `s2a_problems` |
| PO1〜PO3・両方のきぜつ・BY1・PF2・PF3・MG2 ほか | 未採用（続行側でも今のまま止める） | 10 章・11 章 | — |

## v0.142: 規約集合の識別・版の管理と、共通処理基盤 S1

[ruleset-foundation-v0.142.md](ruleset-foundation-v0.142.md)。利用者が承認した設計方針（2026-11-04。エンジンの設計方針で、公式の裁定ではない）で、規約集合を対戦へ渡し状態に持つ基盤を実装した。
実装した集合は今の挙動の集合と旧状態用の集合だけで、共通規約の案 27 件・続行規約は採用していない。止め方・乱数・選択肢は変えていない。書き出しの形式は 35。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 規約集合の識別（ID・版・規約・照合値）と、同じ ID・版の内容の不変 | 実装済み・テスト済み | 4 章 | test_conventions_v0_142 `IdentityTest` |
| 構成の検査（未知・重複・競合・依存・未実装・区分・完全性） | 実装済み・テスト済み | 5 章 | 同 `ValidationTest` |
| `new_game` の受け取り・状態の保持・延長戦・複製・登録の変更の拒否 | 実装済み・テスト済み | 3 章 | 同 `GameTest` |
| 記録のない旧状態 | 条件つきで旧状態用の集合・判断できなければ拒否 | 6 章 | 同 `LegacyTest` |
| 書き出しの形式 35・観測の識別 | 実装済み・テスト済み | 7 章 | 同 `ExportTest`・log_audit |
| 止める箇所の続行規約の照会 | どの場面も「なし」（コマンドの拒否の箇所は未接続） | 8 章 | 同 `test_unresolved_stops_have_no_continuation` |
| プレイ用の続行規約・完全性の判定 | 未実装（採用していない） | 10 章 | — |

## v0.141: サイドを取る順番の件の最終整理（互換性の例外・期待値・旧状態の拒否）

[prize-order-v0140-cleanup-v0.141.md](prize-order-v0140-cleanup-v0.141.md)。サイドを取る順番の規約（利用者の指定）は変えていない。旧経路の記録と全体では比べない対戦を、規約の変更が加えた差だけに限り、5 つの対戦のテストで prize_first の答えを
別に数え、旧版の状態と矛盾する状態の拒否の文を書き分けた（例外の種類・コードは同じ）。書き出しの形式は 34 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 旧経路の記録の例外の対戦 | 規約の変更が加えた差だけを許す | 2 章 | test_prize_order_cleanup_v0_141 `RuleChangedChainTest` |
| accepted と prize_first の答え | 分けて数える（accepted は v0.139 までの値） | 3 章 | 5 つの対戦のテストの `test_counts` |
| 前の版の決定・知らない再開先・情報の不足・矛盾 | 書き分けて拒否する（作った版を推測しない） | 4 章 | 同 `StateClassificationTest`・`OldStateOriginTest` |

## v0.140: サイドを取る順番の利用者の指定と、知らない再開先の決定の拒否

[prize-order-user-rule-v0.140.md](prize-order-user-rule-v0.140.md)。利用者の指定（2026-11-03。公式の裁定ではない）で、同じきぜつの処理で両方がサイドを取るときは、おもて・うら・特殊能力の有無によらず、番のプレイヤーが先に取る
プレイヤーを選ぶ決定（`prize_first`）を出し、選ばれたプレイヤーがまとめて取ってから、もう一方が取る（v0.139 の「おもてのサイドがあるときだけ、1 枚ごと」を置きかえた）。この版が扱えない
再開先の決定を待つ状態（後の版の写し・v0.139 の `prize_order`）は、観測・コマンドの前に `UNSUPPORTED_DECISION` で拒否する（両モード共通の不具合の修正）。書き出しの形式は 34 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 両方が取るときはいつも先に取るプレイヤーを選ぶ・まとめて取る | 実装済み・テスト済み | 利用者の指定 USER-PRIZE-ORDER-ALWAYS-CHOSEN・USER-PRIZE-ORDER-PER-PLAYER（2 章） | test_prize_order_user_rule_v0_140 |
| 知らない再開先・前の版の決定の明示的な拒否 | 実装済み・テスト済み | 3 章 | 同 `UnsupportedDecisionTest`・`OldVersionStateTest` |
| v0.138・v0.139 の両方が取る途中の状態 | 続けない（`StateIntegrityError`） | 2.3 節 | 同 |
| 取ったサイドの位置の観測 | 変えていない（承認ではない） | 2.6 節 | — |

## v0.139: 同時のきぜつでサイドを取る順番と、HC1 の手順 4 のコイン

[prize-order-hc1-fix-v0.139.md](prize-order-hc1-fix-v0.139.md)。正規化の再検証（[normalization-revalidation.md](normalization-revalidation.md)）で両モード共通の不具合の候補とした 2 件を直した。同時のきぜつで両方がサイドを取り、
どちらかのサイドにおもてのカードがあるとき、番のプレイヤーが次に取るプレイヤーを選ぶ決定（`prize_order`。p.325）を出す（すべてうらなら v0.2f の正規化のまま）。「はがしてすてる」ワザを
p.309 の手順 4 のコイン（すなかけなど・［はんこう］）があるときに使うなら、こんらん・ベイビィと同じくコインの前に HC1（`UNRESOLVED_DISCARD_ENERGY_TIMING`）で止める。HC1 は未解決のまま。
厳密モード・プレイ用モードは実装していない。カードの登録・写し・研究の対応表・停止コード・書き出しの形式（34）は変えていない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 次にサイドを取るプレイヤーの決定（おもてのサイドがあるときだけ。決めるのは番のプレイヤー。1 つずつ次を選ぶ） | 実装済み・テスト済み | 2 章（p.325 の当てはめは SUPPORTED の導出のまま） | test_prize_order_hc1_fix_v0_139 `LegalPrizeOrderTest`・`PartialFaceUpTest`・`SuddenDeathPrizeOrderTest` |
| HC1 を手順 4 のコイン（すなかけなど・［はんこう］）でも止める（コインの前） | 実装済み・テスト済み（［はんこう］は補助関数だけ） | 3 章 | 同 `LegalHc1Test`・`ConstructedHc1Test` |
| 基点との比較（lockstep・旧バッチ 630 局・サドン・デス 200 局） | 確かめた（違いは新しい HC1 の停止と順番の決定だけ） | 4 章 | — |
| 自分だけが知っているうらのサイドでの順番の情報 | 未確認 | 2.5 節 | — |
| HC1 の問い・p.325 の当てはめの公式資料 | 裁定が未解決（変えていない）・未確認 | 7 章・8 章 | — |

## v0.138: 遺跡の石版の拒否の理由の文・エネルギー増幅装置の UPZ2 による情報漏れの修正

[oracle-leak-fixes-v0.138.md](oracle-leak-fixes-v0.138.md)。v0.137 で見つけた PSP-RUIN-WALL-BLOCKED-REASON-ORACLE（遺跡の石版 neo2-054・neo2-057）・PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE
（エネルギー増幅装置 neo4-102）を修正した。使う前・段階 1 の確かめを、配分を読まない下限（`effects.bench_entry_unconfirmed`・`deck_target_lower_bound`）に替え、足りなければ既存のコード
（GG1・MG1・DW1・UPZ2）のまま決まった文で止める（**情報漏れを防ぐための保守的な制限**）。GG1・UPZ2 などの裁定は未解決のまま。カードの登録・写し・研究の対応表・書き出しの形式（34）は
変えていない（対応 1,374 枚・停止コード 316）。新しい停止コードはない。比較プローブで見つけた 2 件（［INCREASE］・キョウのコクーンの［うか］）は修正していない（版の文書 7 章）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 遺跡の石版のガスのもとの拒否（配分によらないコード・決まった文。受理・拒否は同じ） | 実装済み・テスト済み | 3 章 | test_oracle_leak_fixes_v0_138 `RuinWallTwinTest`・`BenchEntryHelperTest` |
| エネルギー増幅装置の使う宣言・段階 1 の UPZ2（下限で確かめる。基本エネルギーカードをもどす答えはいつも止めない） | 実装済み・テスト済み | 5 章 | 同 `AmplifierTwinTest`・`AmplifierSafePathTest` |
| 錯乱ジム・［ちえくらべ］・保存と復元・延長戦・合法な操作の列 | 実装済み・テスト済み | 5.5 節・6 章 | 同 `AmplifierRoutesTest`・`LegalPathTest` |
| 保守的な制限（増幅装置: 実際には山札にあっても下限 0 なら特殊エネルギーをもどせない） | エンジンの制限 | 5.3 節 | 同 `AmplifierSafePathTest.test_over_rejection_when_basic_energy_is_actually_in_the_deck` |
| GG1・MG1・DW1・UPZ2・ST1 | 裁定が未解決（変えていない） | 11.3 節 | — |
| ［INCREASE］の PW3・キョウのコクーンの DV2（この版で見つけた漏れ）・PSP-DECK-CONTENT-PRECHECKS の残り | 未修正（記録だけ）・未確認 | 7 章 | — |

## v0.137: 山札から選ぶトレーナーの使う前の拒否による情報漏れの修正

[deck-search-oracle-v0.137.md](deck-search-oracle-v0.137.md)。停止の方針の分類で見つけた PSP-ST1-DECK-ORACLE（エネルギー転送 PMCG3-044・ボスのやりかた PMCG4-060・タケシの育て方
PMCG5-077・遺跡の石版 neo2-054／neo2-057）・PSP-FC1-ENERGY-ARK-ORACLE（エネルギーアーク neo2-053）を修正した。使う前の確かめを、配分を読まない下限（`effects.deck_target_lower_bound`）に
替え、足りなければ既存の ST1・FC1 のまま使う前に止める（**情報漏れを防ぐための保守的な制限**。実際には山札にある場面も止める）。ST1・FC1 の裁定は未解決のまま。カードの登録・写し・
研究の対応表・書き出しの形式（34）は変えていない（対応 1,374 枚・停止コード 316）。新しい停止コードはない。比べる検査で見つけた 2 件（遺跡の石版の理由の文・エネルギー増幅装置）は
修正していない（版の文書 9 章）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 配分を読まない下限（本人に見えない自分のカードの集合と公開の枚数だけで決まる。状態・乱数・ログを変えない） | 実装済み・テスト済み | 4 章 | test_deck_search_oracle_v0_137 `LowerBoundTest`・`TwinTest` |
| 受け付ける場面の処理（選ぶ・見せる・手札・ベンチ・切る・エネルギーアークの「おもて」0〜2） | 実装済み・テスト済み | 5 章 | 同 `SafePathTest`・`LegalPathTest` |
| 条件の順・選ばなくてよい検索・トラッシュの検索・ほかの FC1 を変えない | 実装済み・テスト済み | 3 章・6 章 | 同 `UnchangedChecksTest` |
| 錯乱ジム・［ちえくらべ］・おもての山札・延長戦・保存・所有者の変更 | 実装済み・テスト済み | 4.5 節・6 章 | 同 `ChaosGymTest`・`MindGamesTest`・`FaceUpDeckTest`・`SuddenDeathTest`・`PersistenceTest`・`OwnershipTest` |
| 保守的な制限（実際には山札にあっても止める。遺跡の石版はサイド 3 枚以下まで使えない など） | エンジンの制限 | 5.2 節 | 同 `SafePathTest.test_over_rejection_when_the_target_is_actually_in_the_deck` |
| ST1（UQ-CARD-USE-WITHOUT-TARGET）・FC1（UQ-STATED-COUNT-SHORT） | 裁定が未解決（変えていない） | 12.3 節 | — |
| 遺跡の石版の理由の文・エネルギー増幅装置の UPZ2（v0.137 で見つけた漏れ） | 未修正（記録だけ） | 9 章 | — |

## v0.136: カードめくりゲームの答えの受理・拒否による情報漏れの修正

[card-flip-answer-rejection-v0.136.md](card-flip-answer-rejection-v0.136.md)。カードめくりゲーム（neo1-080）で、おもてのカードのある山札（フラッシュ）の正解（使ったプレイヤーが 2 枚引く）・
正解でない（引かない）の両方の結果を使う前に確かめ、正解の引き方が既存の止め方（FU3）に当たれば使う前に止める（**情報漏れを防ぐための保守的な制限**。正解でないなら進められる場面も
止める）。v0.135 までは答えの段で正解だけが止まり、答えの受理・拒否から相手のうらのサイドの種類が分かった（v0.135 の横断調査で見つけた。棚卸しの追記 GAP-CARD-FLIP-REJECTION-ORACLE）。
FU3 などの裁定は未解決のまま。カードの登録・写し・研究の対応表・書き出しの形式（34）は変えていない（対応 1,374 枚・停止コード 316）。新しい停止コードはない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 正解・正解でないの両方の結果を使う前に確かめる（`quiz_draw_outcome_stop` の `outcomes`。使ったプレイヤーの山札の公開の枚数だけで決まる。状態・乱数・ログを変えない） | 実装済み・テスト済み | 4 章 | test_card_flip_answer_rejection_v0_136 `TwinRejectionTest`・`ShapeMatrixTest` |
| ほかのクイズ 4 種類の動きを保つ（`outcomes` の既定は v0.135 と同じ） | 実装済み・テスト済み | 4 章 | 同 `SharedCheckTest`・test_quiz_answer_rejection_v0_135・test_blaines_quiz_heights_v0_129 |
| 受け付ける場面を保つ（おもてなし・相手の山札だけ・いちばん上だけ・山札 0／1／不足／十分。3 つの答えのすべてが原文どおり） | 実装済み・テスト済み | 5 章 | 同 `LegalPathTest`・`ShapeMatrixTest` |
| 選ぶサイド・無効な選択と答え・保存と復元 | 実装済み・テスト済み | 6 章 | 同 `LegalPathTest`・`DecisionAndPersistenceTest` |
| 錯乱ジム・サイキックコントロールの選べるカード・［ちえくらべ］・延長戦（今の区間だけを見る） | 実装済み・テスト済み（サイキックコントロールは確かめの関数だけ） | 7 章 | 同 `ChaosGymTest`・`PsychicControlChoicesTest`・`MindGamesTest`・`SuddenDeathSegmentTest` |
| フラッシュのおもての山札の論点（UQ-FLASH-FACE-UP-DECK・FU3） | 裁定が未解決（変えていない） | 5 章 | — |

## v0.135: クイズの答えの受理・拒否による情報漏れの修正

[quiz-answer-rejection-v0.135.md](quiz-answer-rejection-v0.135.md)。カツラのクイズ その2（GD5-017）・その3（PMCG6-082）・ポケモン性格判定（neo4-105）で、おもてのカードのある山札（フラッシュ）の
正解・正解でないの両方の引き方を使う前に確かめ、どちらかが既存の止め方（FU3 など）に当たれば使う前に止める（**情報漏れを防ぐための保守的な制限**。片方の結果だけなら進められる場面も
止める）。v0.134 までは答えの段で止め、同じ答えの受理・拒否が置いたカードで変わった（棚卸しの GAP-QUIZ3/QUIZ2/PERSONALITY-REJECTION-ORACLE）。FU3 などの裁定は未解決のまま。カードの登録・写し・
研究の対応表・書き出しの形式（34）は変えていない。新しい停止コードはない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 両方の引き方を使う前に確かめる（`effects.quiz_draw_outcome_stop`。その1 と共通。公開の枚数だけで決まる。状態・乱数・ログを変えない） | 実装済み・テスト済み | 4 章 | test_quiz_answer_rejection_v0_135 `TwinRejectionTest`・`ShapeMatrixTest` |
| 受け付ける場面を保つ（おもてなし・いちばん上だけ・山札 0／1／不足／十分。正解・正解でないの両方が引く → 手札にもどす まで進む） | 実装済み・テスト済み | 5 章 | 同 `LegalPathTest`・`ShapeMatrixTest` |
| 錯乱ジム（使う前に止めてコインを投げない・借りたプレイヤーの確かめ）・［ちえくらべ］（止めるときは決定もコインもない）・延長戦（今の区間だけを見る） | 実装済み・テスト済み | 7 章 | 同 `ChaosGymTest`・`MindGamesTest`・`SuddenDeathSegmentTest` |
| 拒否による情報漏れの比べる検査（`log_audit.twin_command_problems`） | 実装済み・テスト済み（修正の前の木で 12 の組すべてを検出） | 6 章 | 同 `TwinRejectionTest` |
| 対戦の道具が正解を状態から読まずに答える（v0.63 の方策を公開の情報から） | 実装済み・対戦で確かめた | 6.2 節 | 10 章 |
| カードめくりゲーム（neo1-080）の同じ型の漏れ | 未対応（この版の対象外。変えていない） | 8 章 | — |
| フラッシュのおもての山札の論点（UQ-FLASH-FACE-UP-DECK・FU3） | 裁定が未解決（変えていない） | 5 章 | — |

## v0.134: サドン・デスの延長戦の開始（`StartSuddenDeath`）

[sudden-death-v0.134.md](sudden-death-v0.134.md)。`Phase.SUDDEN_DEATH` に移った対戦から、p.324 の手順（既存の確認記録 simultaneous-ko-v0.2f.md 2 章の引用の再利用）にしたがって、
すべてのカードを最初のデッキの状態にもどし、サイド 1 枚で準備からやり直す延長戦を始める。とりかえっこプリーズで交換したカードを出所にもどすのは**利用者の指定**
（USER-SUDDEN-DEATH-OWNERSHIP-RESET。2026-11-02）で、UQ-SWAP-PLEASE-OWNERSHIP は未解決のまま。カードの登録・写し・研究の対応表は変えていない（対応 1,374 枚・停止コード 316 のまま）。
書き出しの形式は 34。新しい拒否のコード `NOT_SUDDEN_DEATH`・`SUDDEN_DEATH_NOT_STARTED`（IllegalActionError）・`UNSUPPORTED_SUDDEN_DEATH_INITIAL_DECK`（エンジンの未対応）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 延長戦の開始の操作（`StartSuddenDeath`。項目なし・自動では始めない・整合したサドン・デスの状態だけ） | 実装済み・テスト済み・対戦で確かめた | 3 章 | test_sudden_death_v0_134 `NaturalStartTest`・`RejectionTest` |
| すべてのカードを最初のデッキの状態にもどす（全領域・uid は同じ・山札は uid の順から切る） | 実装済み・テスト済み・対戦で確かめた（どうぐ・「ばける」・［エネエネ］・うらのカード・くすぐりマシーン・スタジアムは構築のテストだけ） | p.324・5 章・6 章 | 同 `NaturalStartTest`・`ZoneRestorationTest` |
| 交換・再交換したカードを出所（最初のデッキに入れたプレイヤー）にもどす | 実装済み・テスト済み・対戦で確かめた | 2.2 節（利用者の指定） | 同 `SwapOwnershipTest` |
| サイド 1 枚の準備・「取ったサイドの数」（おんねん）を延長戦の枚数から求める | 実装済み・テスト済み・対戦で確かめた（おんねんは単体のテストだけ） | p.324・5 章 | 同 `ExtensionGameTest` |
| 前の区間の盤面・効果・回数・履歴・所有者の変更・結果を持ち越さない（項目ごとの扱い `SEGMENT_FIELD_POLICY`） | 実装済み・テスト済み | 5 章 | 同 `RecordTest`・`NaturalStartTest` |
| 区間の記録（`segments`）・新しい区間のログ・区間の境界のイベント `sudden_death_started` | 実装済み・テスト済み | 4 章 | 同 `NaturalStartTest` |
| 乱数は入力の状態から続ける・同じ入力は同じ結果・拒否は乱数を使わない | 実装済み・テスト済み・対戦で確かめた | 6 章 | 同 `NaturalStartTest`・`RejectionTest` |
| 観測（`segment`・`visible_segment_logs`）・新しい手札・山札・サイドを漏らさない | 実装済み・テスト済み・対戦で確かめた | 8 章 | 同 `NaturalStartTest`・`ZoneRestorationTest` |
| 延長戦の準備の停止（切り直しの補償・化石の手札 PF1）を通常の準備と同じに保つ | 実装済み・テスト済み（正式な対戦では起きていない） | 6 章 | 同 `ZoneRestorationTest` |
| 延長戦の中の再度のサドン・デスから次の延長戦（回数の上限なし） | 実装済み・テスト済み・対戦で確かめた | p.324・2.1 節 | 同 `RepeatedSuddenDeathTest` |
| 保存と復元・形式 34・旧形式の拒否・旧保存状態 | 実装済み・テスト済み | 7 章 | 同 `SerializationTest` |
| ログの監査（区間の境界・最初のデッキ・サイドの枚数・所有者）と、わざと誤らせた状態の検出 | 実装済み・テスト済み | 9 章 | 同 `AuditDetectsTamperingTest` |
| 交換したカードの持ち主（歴史資料上の問い。UQ-SWAP-PLEASE-OWNERSHIP） | 裁定が未解決（エンジンは利用者の指定で処理する） | 2.2 節 | — |

## v0.133: ひかるバンギラス（neo4-082）と、2 つのワザの処理（利用者の指定）

[shining-tyranitar-v0.133.md](shining-tyranitar-v0.133.md)。ひかるバンギラス（neo4-082）を登録した（対応 1,373 → 1,374 枚。通常対戦の対象 1,374 のうち未登録 1 → 0）。2 つのワザの原典で決まらない
部分は**利用者の指定**（USER-MOUNTAIN-CRUSH-MILL-UP-TO-DECK・USER-DESTRUCTIVE-FIRE-DECLARE-ORDER-UP-TO）で処理する。公式の裁定・最新の説明・エラッタ・転記の訂正ではなく、kyuura の
UQ-STATED-COUNT-SHORT・UQ-DESTRUCTIVE-FIRE-FAILURE は未解決のまま。写しの元・研究の基準は kyuura 71d1728、身長の写しは 9242b9b のまま。書き出しの形式は 33 のまま。新しい停止コードはない（316）。
**未登録 0 は、全局面の完全対応・全裁定の解決ではない**（研究上の未解決・エンジンの未対応・目録の対象外 45 項目は残る）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| マウンテンクラッシュ（30 が先・「うら」まで投げる（山札 0 枚でも）・min(「おもて」, 山札) だけトラッシュ・山札切れは番の最初に引くときだけ） | 実装済み・テスト済み・対戦で確かめた（山札の不足は単体のテストだけ） | CR-MOUNTAIN-CRUSH-PROCEDURE・CR-UNTIL-TAILS-NOT-CAPPED・3 章（利用者の指定）・4 章 | test_shining_tyranitar_v0_133 `MountainCrushTest` |
| 相手のポケモンへの防護を相手の山札に当てはめない（既存の `MillOpponentDeck` の扱い） | 実装済み・テスト済み | 4 章 | 同 `MountainCrushTest` |
| はかいのほのおの宣言の条件（炎エネルギーカード 1 枚以上。0 枚は状態を変えずに拒否） | 実装済み・テスト済み（正式な対戦では起きていない） | 3 章（利用者の指定）・5 章 | 同 `DestructiveFireTest` |
| はかいのほのおの順番（コイン → 自分の炎 → 50 → 相手のエネルギーカード）・「おもて」0 の成功・相手の不足（あるだけ） | 実装済み・テスト済み・対戦で確かめた | 3 章・5 章 | 同 `DestructiveFireTest` |
| はかいのほのおの防護（ダメージだけ・効果も。相手が防護されてもコインと自分の炎のトラッシュ） | 実装済み・テスト済み | 5 章 | 同 `DestructiveFireTest` |
| 炎エネルギーカードに特殊エネルギーを数えるか・変身の色（RB1・BZ2・MEC1・CE3・TE1・SV5・TC1） | 裁定が未解決（既存の止め方。今回の指定は決めていない） | UQ-SPECIAL-ENERGY-AS-TYPED-ENERGY・5 章 | 同 `DestructiveFireTest` |
| コピー（ゆびをふる・［サイコリンク］。実際に使うポケモンのカードで数える。説明が条件を書かないコピーは既存の HC9） | 実装済み・テスト済み（正式な対戦ではゆびをふるのマウンテンクラッシュ 2 回） | 5 章 | 同 `MountainCrushTest`・`DestructiveFireTest` |
| ナツメのESP（コインだけを置きかえ、トラッシュ・ダメージをくり返さない） | 実装済み・テスト済み（正式な対戦では起きていない） | 6 章 | 同 |
| 先読み（`capped_classes`・種類ごとのトラッシュの組。上限 4,096・512 は変えていない） | 実装済み・テスト済み | 6 章 | 同 |
| 決定をまたぐ保存と復元・不正な答え・観測（`user_rule_count_short` は公開） | 実装済み・テスト済み | 7 章 | 同 `PersistenceAndAnswersTest` |
| ログの監査（宣言の前の数との照らし）と、わざと誤らせたログの検出 | 実装済み・テスト済み | 8 章 | 同 `AuditTamperingTest` |
| デッキに 1 枚まで（v0.82 の `deck_limit`） | 実装済み・テスト済み | ルール文 | 同 `RegistrationTest` |
| 山札・エネルギーカードが足りないとき・失敗の判定と順番（歴史資料上の問い。UQ-STATED-COUNT-SHORT・UQ-DESTRUCTIVE-FIRE-FAILURE） | 裁定が未解決（エンジンは利用者の指定で処理する） | 3 章 | — |

## v0.132: ヤドキング（neo1-049）と、［ちえくらべ］の使うかの選択・投げる時点（利用者の指定）

[slowking-mind-games-v0.132.md](slowking-mind-games-v0.132.md)。ヤドキング（neo1-049）を登録した（対応 1,372 → 1,373 枚。対象 1,374 のうち未対応 2 → 1: neo4-082）。［ちえくらべ］の使うかの選択と
投げる時点は**利用者の指定**（USER-MIND-GAMES-OPTIONAL-BEFORE-COST: 任意発動。見せて使えるかを確かめたあと・使うための条件を払う前）で処理する。公式の裁定・最新の説明・エラッタ・
印刷の訂正ではなく、kyuura の UQ-MIND-GAMES-OPTIONAL・UQ-MIND-GAMES-TRAINER-STEP は未解決のまま。写しの元・研究の基準は kyuura 71d1728、身長の写しは 9242b9b のまま。書き出しの形式は 33 のまま。
新しい停止コードは 3 つ（MG1〜MG3。停止コード 316）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ［ちえくらべ］の範囲（バトル場・ねむり・マヒ・こんらんでない・力が消えていない・相手が手札から使うトレーナー（スタジアム・どうぐを含む）。ベンチ・自分のトレーナー・手札以外から使うカードには機会がない） | 実装済み・テスト済み | CR-MIND-GAMES-SCOPE・CR-MIND-GAMES-STADIUM-TOOL・4 章 | test_slowking_mind_games_v0_132 `ScopeTest` |
| 使わない・「おもて」・「うら」（「おもて」は条件を払わず効果もなく、使ったプレイヤーの山札の上。「うら」・使わないは条件・効果が 1 回だけ。使えないカードでは選択もコインもない） | 実装済み・テスト済み | 3 章（利用者の指定）・5 章 | 同 `ThreePathsTest`（正式な対戦でも起きた） |
| スタジアム（場に出さない・前のスタジアムは残る）・どうぐ（つけない） | 実装済み・テスト済み | 3 章・5 章 | 同 `ScopeTest` |
| 使わない枝で進めない使用は、見せる前に拒否する（見せたあと・コインのあとに拒否へ変えない） | 実装済み・テスト済み | 5 章 | 同 `DeclineLookaheadTest`・`ScopeTest` |
| 錯乱ジムとの前後（MG1）・ポケモンとして出すトレーナー（MG2）・使ったら番が終わるトレーナー（MG3）・おもての山札（FU4） | 裁定が未解決（止める） | 6 章 | 同 `ScopeTest` |
| 写した力（［へんしん］・「ばける」）は持っている今のポケモンで判定する。［すごいへんしん］の経路は単体のテストなし | 実装済み・テスト限定 | 4 章 | 同 `CopyAndEspTest` |
| ナツメのESPは特殊能力のコインに当たらない | 実装済み・テスト済み | 7 章 | 同 `CopyAndEspTest` |
| 交換で受け取ったトレーナーカードは受け取ったプレイヤーの山札の上（v0.130 の利用者の指定） | 実装済み・テスト済み | 7 章 | 同 `OwnershipTest` |
| 決定をまたぐ保存と復元・不正な答え・同じ答えのやり直し・見える範囲 | 実装済み・テスト済み | 7 章 | 同 `PersistenceAndAnswersTest` |
| マッドインパクト（既存の `CoinBonusDamageAndConfuse(10)`。「追加して、」の書き方を受け付ける） | 実装済み・テスト済み | 8 章 | 同 `MudImpactTest`（正式な対戦でも宣言された） |
| ログの監査（機会の有無・コイン・阻止・山札への移動・支払いのないこと）と、わざと誤らせたログの検出 | 実装済み・テスト済み | 9 章 | 同 `AuditTamperingTest` |
| 使うかを選べるか・投げる時点（歴史資料上の問い。UQ-MIND-GAMES-OPTIONAL・UQ-MIND-GAMES-TRAINER-STEP） | 裁定が未解決（エンジンは利用者の指定で処理する） | 3 章 | — |

## v0.131: ナッシー[Exeggutor] 2 枚と、日英併記の名前の扱い（利用者の指定）

[exeggutor-bilingual-names-v0.131.md](exeggutor-bilingual-names-v0.131.md)。ナッシー[Exeggutor]（PR1-075・PR1-077）を登録した（対応 1,370 → 1,372 枚。対象 1,374 のうち未対応 4 → 2:
neo1-049・neo4-082）。英語の併記は**利用者の指定**（USER-BILINGUAL-NAME-JAPANESE）で翻訳の表示として扱い、名前「ナッシー」・進化元「タマタマ」・ワザ名「ふみつけ」で判定する。公式の裁定・
最新の説明・エラッタ・転記の訂正ではなく、kyuura の UQ-BILINGUAL-NAME-GLOSS は未解決のまま。ふみつけは印刷の文面で、既存の `CoinBonusDamage(10)`。写しの元・研究の基準は kyuura 71d1728、
身長の写しは 9242b9b のまま。書き出しの形式は 33 のまま。新しい停止コードはない。PR1-075 の印刷は未確認（原典照合済みとはしない）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 判定に使う名前・進化元・ワザ名を登録（`effects.USER_SPECIFIED_NAMES`）のある 2 枚だけ定義に入れ、写しの原文を `printed_name_ja` に残す（写しの値が記録と違えば当てはめず未対応。ほかのカードの名前・括弧書きは変えない） | 実装済み・テスト済み | 3 章・4 章（利用者の指定） | test_exeggutor_bilingual_names_v0_131.py `OriginalTextTest` |
| デッキの同じ名前（通常のナッシーと合わせて 4 枚まで。5 枚目は拒否。エリカのナッシー・わるいナッシーは別の名前） | 実装済み・テスト済み | p.308・3 章 | 同 `DeckTest` |
| 進化元「タマタマ」（PMCG2-006・neo4-049）からの進化と、名前の違うポケモン（エリカのタマタマ・コラッタ）からの拒否 | 実装済み・テスト済み | p.309・p.310・3 章 | 同 `EvolutionTest`（正式な対戦でも起きた） |
| 名前を指定する効果（名前・進化元で山札から選ぶ共通の処理）・同じ名前を比べる効果（スロットゲーム） | 実装済み・テスト済み | 6 章 | 同 `EvolutionTest`・`SameNameEffectTest` |
| カツラのクイズ その3（伝えるワザ名「ふみつけ」・答えの名前の候補に英語の併記の別の候補がない・「ナッシー」が正解） | 実装済み・テスト済み | 3 章・6 章 | 同 `QuizTest`（正式な対戦でも起きた） |
| カツラのクイズ その1（図鑑番号がないので選ぶと止める。補わない） | エンジンの未対応（既存） | 6 章・8 章 | 同 `QuizTest` |
| ふみつけ（無無・20+。「おもて」なら 30・「うら」なら 20、エネルギー不足の拒否、弱点） | 実装済み・テスト済み | 5 章 | 同 `StompTest`（正式な対戦でも宣言された） |
| ゆびをふる（まねたワザの供給元は対象のカード）・へんしん（今の姿の名前「ナッシー」・ワザはそのカードのふみつけ） | 実装済み・テスト済み | 6 章 | 同 `CopyTransformTest` |
| 観測（提示する日本語名と原文を別の欄に）・保存と復元のあとの同じ判定 | 実装済み・テスト済み | 7 章 | 同 `OriginalTextTest`・`PersistenceTest` |
| 採用の記録・研究の対応表・利用者の指定の記録の検査（`user_specified_name`・`user_specified_names`・事例の扱い `user_specified_name`） | 実装済み・テスト済み | 3 章 | 同 `RegistrationTest`、scripts/check_card_sources.py・scripts/check_research_links.py |
| 日英併記の名前の扱い（歴史資料上の問い。UQ-BILINGUAL-NAME-GLOSS） | 裁定が未解決（エンジンは利用者の指定で処理する） | 3 章 | — |
| PR1-075 の印刷・図鑑番号 | 原典未確認・写しにない（補わない） | 2 章・8 章 | — |

## v0.130: とりかえっこプリーズと、交換したカードの対戦の中の所有者（利用者の指定）

[trade-please-ownership-v0.130.md](trade-please-ownership-v0.130.md)。とりかえっこプリーズ（PR1-027）を登録した（対応 1,369 → 1,370 枚。対象 1,374 のうち未対応 5 → 4: PR1-075・PR1-077・
neo1-049・neo4-082）。処理に使う文面は最新の説明 LD-PR1-027-TRAINER。交換が成立した 2 枚の対戦の中の所有者は**利用者の指定**（USER-SWAP-OWNERSHIP-RECEIVER。受け取ったプレイヤー）で、
公式の裁定・エラッタ・印刷の訂正・最新の説明ではない。kyuura の UQ-SWAP-PLEASE-OWNERSHIP は未解決のまま。写しの元・研究の基準は kyuura 71d1728、身長の写しは 9242b9b のまま。書き出しの形式は 33。
新しい停止コードはない（CH1 を再利用）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 使うための条件（このカードを除いた手札と相手の手札が 1 枚以上。満たさなければ変更なしに拒否） | 実装済み・テスト済み | CR-SWAP-PLEASE-USE-CONDITION・5 章 | test_trade_please_v0_130.py `UseConditionTest` |
| 見る → 選ぶ → 見せて選ばせる → たずねる → オーケーなら交換・オーケーでないなら 2 枚引く（引けるだけ） | 実装済み・テスト済み | CR-SWAP-PLEASE-PROCEDURE・LD-PR1-027-TRAINER・5 章 | 同 `FlowTest` |
| 不正な答えの拒否（状態・乱数・ログを変えない）・決定をまたぐ保存と復元 | 実装済み・テスト済み | 5 章・7 章 | 同 `InvalidAnswerTest`・`PersistenceTest` |
| 交換した 2 枚の所有者の変更を、2 枚の移動と一体で行う（出所 `origin`・記録 `ownership_changes`。uid は付け直さない。片方だけの状態を作らない） | 実装済み・テスト済み | 3 章・4 章（利用者の指定） | test_ownership_exchange_v0_130.py・test_trade_please_v0_130.py |
| 交換したあとの使う・トラッシュ・山札・サイド・場（進化の重なり・つけたカード・きぜつ・退化・手札にもどす）・再交換は新しい所有者を基準にし、あとから重ねたカードの所有者は変えない | 実装済み・テスト済み | 4 章 | test_trade_please_v0_130.py `AfterExchangeTest`・`ReExchangeTest` |
| 不変条件（デッキの保存則を出所で数える・変更の記録とカードの表・ログの整合）と書き出しの形式 33（形式 1〜32 は所有者の変更があると拒否） | 実装済み・テスト済み | 4 章・7 章 | test_ownership_exchange_v0_130.py |
| 見える範囲（選んだカード・交換したカード・所有者の変更は交換した 2 人だけ。観戦者には成立と枚数だけ。出所を観測に出さない） | 実装済み・テスト済み | 8 章 | test_trade_please_v0_130.py `ObservationTest` |
| ログの監査（対戦開始時の持ち主と交換のログから所有者を組み立て直す。誤らせた所有者・行き先・記録を見つける） | 実装済み・テスト済み | 9 章 | 同 `AuditTamperingTest` |
| 錯乱ジムで相手がかわりに使う（「あなた」「相手」が決まらない。UQ-CHAOS-GYM-BORROWED-TURN） | 裁定が未解決（止める） | 6 章 | 同 `ChaosGymTest` |
| 交換したカードの対戦の中の持ち主（歴史資料上の問い。UQ-SWAP-PLEASE-OWNERSHIP） | 裁定が未解決（エンジンは利用者の指定で処理する） | 3 章 | — |
| ちえくらべ（neo1-049）との組み合わせ・サイキックコントロールで使う経路の専用の確かめ | 未対応（登録していない）・既存の扱いのまま（専用のテストはない） | 6 章・12 章 | — |

## v0.129: カツラのクイズ その1と、公式図鑑の種族の身長の参照値

[blaines-quiz-heights-v0.129.md](blaines-quiz-heights-v0.129.md)。カツラのクイズ その1（GD5-016）を登録した（対応 1,368 → 1,369 枚。対象 1,374 のうち未対応 6 → 5）。正解の身長は、
kyuura 9242b9b の公式図鑑の種族の身長（全国図鑑 No.001〜251・通常の姿）を置いたカードの図鑑番号で引いた値で、**利用者の指定**（USER-QUIZ-HEIGHT-OFFICIAL-ZUKAN）。印刷の訂正・
公式の裁定・最新の説明・エラッタではない。写しの元・研究の基準は kyuura 71d1728 のまま。書き出しの形式は 32 のまま。新しい停止コードはない（QZ1 を再利用）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 身長の写し（251 件・原表記と整数 cm・出典・取得日・ハッシュ）と、抽出・読み込みの検査（範囲・重なり・欠け・通常の姿・換算・出典。欠けを 0cm にしない） | 実装済み・テスト済み | 2 章 | test_species_heights_v0_129.py |
| 図鑑番号だけで種族の身長を引く（名前からの推測・欠けた番号の補いをしない。ポリゴン２ の名前は公式の表記のまま） | 実装済み・テスト済み | 2.3 節 | 同・test_blaines_quiz_heights_v0_129.py `QuizFlowTest` |
| 置く → 名前だけを伝える → 相手が整数 cm で答える → おもてにして判定 → 正解なら相手・正解でないなら使ったプレイヤーが 2 枚引く → 手札にもどす | 実装済み・テスト済み | 4 章 | test_blaines_quiz_heights_v0_129.py `QuizFlowTest` |
| 値で答える決定（`decisions.VALUE_RANGE`。1〜2^53 − 1 の整数 cm。正解の値の集合に候補を絞らない）と、不正な答えの拒否（状態・乱数・ログを変えない）・人向けの単位の換算（`height_answer_cm`） | 実装済み・テスト済み | 5 章 | 同 `QuizFlowTest`・test_species_heights_v0_129.py |
| 図鑑番号・身長のないカードは選べるが、選ぶと `UNSUPPORTED_QUIZ_HEIGHT_WITHOUT_DEX`・`UNSUPPORTED_QUIZ_HEIGHT_NOT_AVAILABLE` で変更なしに止まる（エンジンの未対応）。すべてがそうなら使う前に止める | 実装済み・テスト済み | 6 章 | 同 `MissingReferenceTest` |
| 手札に「ポケモン」のカードがない（QZ1）・山札が足りない・錯乱ジム・おもての山札（引き方を使う前に確かめる） | 実装済み・テスト済み | 6 章 | 同 `MissingReferenceTest`・`TrainerPathTest` |
| 答えの前に置いたカードの id・uid・図鑑番号・身長・正解を、決定・観測・ログ・拒否の文に出さない。表にしたあとは既存のクイズと同じ公開の範囲 | 実装済み・テスト済み | 7 章 | 同 `VisibilityTest`・`AuditTest` |
| 決定をまたぐ保存・復元（形式 32 のまま）・既存のクイズ その2・その3 の振る舞い | 確かめた | 7 章 | 同 `SaveRestoreTest`・`ExistingQuizTest` |
| 利用者指定の参照値の記録（`USER_SPECIFIED_REFERENCES`・`user_specified_reference`・`latest_descriptions.user_specified_references`。印刷の文面の採用・v0.127 の簡略ルールと別） | 実装済み・テスト済み | 3 章 | 同 `RegistrationTest`・scripts/check_card_sources.py・scripts/check_research_links.py |
| 図鑑番号のないポケモンのカード（225 枚）の身長・カードの時期の図鑑の値との違い | 未対応（参照値がない。推測で補わない） | 2.3 節・11 章 | — |

## v0.128: kyuura の目録の分類の取り込みと、通常対戦の対象の整理

[catalog-scope-migration-v0.128.md](catalog-scope-migration-v0.128.md)。写しの元・研究の基準は kyuura 71d1728（移行の段 v0.128）。書き出しの形式は 32 のまま。新しいカードの登録はない
（対応 1,368 枚のまま）。対象外の 3 件は利用者の指定による実装範囲の指定で、公式の使用禁止・裁定ではない。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 通常対戦の対象を kyuura の明示の分類（`catalog_class` が `battle` かつ `engine_scope` が `target`）から求め、写しの `catalog_scope` に対象の数と対象外の記録を残す（全記録の分類・engine_targets.json との一致を抽出で確かめる） | 実装済み・テスト済み | 2 章・3 章 | test_catalog_scope_migration_v0_128.py `MigrationChainTest`・`CatalogScopeTest` |
| 対象外の記録（PR1-038 タッチ交代！・PRN-048 タッチ世代交代！・PR1-079 カードトレーナー認定証）をデッキの検査で `OUT_OF_ENGINE_SCOPE`（分類・使用範囲・理由つき）で拒否。目録だけの行（PR1-015 など）は `UNKNOWN_CARD` のまま | 実装済み・テスト済み | 4 章 | 同 `DeckScopeTest` |
| 対戦で使える集合・クイズの名前の候補・受け付けの確かめの候補に、対象外の記録・目録だけの行が入らない | 確かめた | 4 章 | 同 `CatalogMixingTest`・test_catalog_contract.py |
| 未対応の数（対象 1,374・未対応 6: GD5-016・PR1-027・PR1-075・PR1-077・neo1-049・neo4-082。対象外の 3 件は数えない） | 確かめた | 5 章 | test_catalog_contract.py `test_target_universe_and_current_unsupported_totals` |
| 専用ルール（ガルーラルール・新ガルーラルール）の対戦 | 未実装（今回の範囲の外。タッチ系の 2 枚は専用ルールで使うカードとして記録に残る） | — | — |

## v0.127: 枚数不足の途中停止と、利用者指定の簡略ルールのプロモ 3 枚

[deferred-shortage-user-promos-v0.127.md](deferred-shortage-user-promos-v0.127.md)。写しの元・研究の基準は kyuura 57d01f4 のまま。書き出しの形式は 32。途中停止は公式の裁定の解決ではなく、
プロモ 3 枚の処理は利用者が指定した簡略ルール（公式の裁定・エラッタではない）です。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 途中停止の基盤（共通の数量処理のチェック地点だけが、実際のコインとそこまでの処理を残した終端の状態を返す。従来の拒否・通常の受理と分ける。渡した状態は変えない） | 実装済み・テスト済み・対戦で確かめた | 5 章 | tests/test_deferred_shortage_user_promos_v0_127.py `FoundationTest` |
| 先読み（途中停止の枝を拒否にしない。H の組 0〜N と N + 1。トラッシュするカードの組はカードの種類ごとに 1 つ）・ナツメのESP（やり直しを聞いてから最後の並びで判断） | 実装済み・テスト済み | 6 章 | 同 `FoundationTest`・`DryUpTest` |
| ドライアップ（相手の場の 1 匹を選んでから「うら」まで投げ、ちょうど H 枚の「水」エネルギーカードをトラッシュ。H < N はすべての組を選べる） | 実装済み・テスト済み・対戦で確かめた | LD-ES2-005-ATK0・LD-QSG-055-ATK0・CR-DRY-UP-PROCEDURE・CR-UNTIL-TAILS-NOT-CAPPED | 同 `DryUpTest` |
| 選んだポケモンの「水」エネルギーカードが「おもて」の数より少ない（DU1） | 裁定が未解決（トラッシュの前に途中停止） | UQ-STATED-COUNT-SHORT | 同 `DryUpTest.test_boundaries` |
| 怪電波マシーン（「うら」まで投げ、ちょうど H 枚のエネルギーカードを相手の手札にもどし、使い終えて番を終える。H = 0 でも番を終える） | 実装済み・テスト済み・対戦で確かめた | CR-THOUGHT-WAVE-MACHINE-PROCEDURE・CR-UNTIL-TAILS-NOT-CAPPED | 同 `ThoughtWaveMachineTest` |
| 相手の対戦ポケモンのエネルギーカードが「おもて」の数より少ない（TW1）・はがせるカードがない（TW2） | 裁定が未解決（TW1 は途中停止・TW2 は使う前に止める） | UQ-STATED-COUNT-SHORT・UQ-CARD-USE-WITHOUT-TARGET | 同 `ThoughtWaveMachineTest`・`FoundationTest` |
| _のピカチュウ（おたんじょうび。誕生日の条件を省く。いつもコイン 1 枚で「おもて」30+50・「うら」30） | 実装済み・テスト済み・対戦で確かめた（利用者が指定した簡略ルール） | 利用者の指定（2026-11-01）・`USER_SIMPLIFICATIONS` | 同 `PromoTest`・`UserSimplificationRecordTest` |
| ハマちゃんのヤドキング（こまったなあ・どつく。発話の条件を省く） | 実装済み・テスト済み・対戦で確かめた（利用者が指定した簡略ルール） | 利用者の指定（2026-11-01）・`USER_SIMPLIFICATIONS` | 同 `PromoTest` |
| 状態の保存（`halt.interruption`・`user_simplifications`。形式 32。途中停止を古い形式に書かない）・不変条件（途中停止だけ専用に確かめる）・ログの監査・対戦の組 v0.127 | 実装済み・テスト済み | 8 章・12 章 | 同 `FoundationTest`・`AuditTest`・`--batch v0.127` |
| 途中停止からの再開 | 未対応（今回の範囲の外） | — | — |
| ひかるバンギラス neo4-082（はかいのほのおの失敗の判定・順番） | 未対応（今回の範囲の外） | UQ-DESTRUCTIVE-FIRE-FAILURE・UQ-STATED-COUNT-SHORT | — |
| 外部照合（pcg-search.com・カードの画像・ガイドブック） | 原典未確認（kyuura の記録を再利用。プロモ 3 枚は利用者の指定） | していない | — |

## v0.126: フラッシュと表向きの山札

[flash-faceup-deck-v0.126.md](flash-faceup-deck-v0.126.md)。写しの元・研究の基準は kyuura 57d01f4（移行の段 v0.126）。書き出しの形式は 31。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準の移行（134a664 → 57d01f4。写しの外の PR1-027 の読点 1 つ。訂正 FIX-PR1-027-TEXT-JA を台帳・画像の照合の記録と照らす） | 実装済み | kyuura の台帳・IMG-PR1-027。エンジンは画像を見ていない | tests/test_flash_faceup_deck_v0_126.py `MigrationChainTest`・`AdoptionRecordTest` |
| 研究の対応表（最新の説明 54・照合 90・裁定 350・論点 90。登録していないトレーナーの最新の説明の欄。フラッシュの事例を FU1〜FU5 に結ぶ） | 実装済み | kyuura 57d01f4 | 同 `ResearchLinksTest`・`RegistrationTest` |
| フラッシュ（相手 → 使った人の順に、それぞれ自分の山札の上の 5 枚を並べ替えて、おもてを上にもどす。120 通りのどの並びも受け付ける。この処理では切らない） | 実装済み・テスト済み・対戦で確かめた | CR-FLASH-PROCEDURE・LD-ES2-035-TRAINER | 同 `ProcedureTest` |
| おもての向き（カードごとの印）・本人の既知の情報・いまの公開（いちばん上のカードの id は全員、自分で並べたカードは持ち主だけ。uid は書かない） | 実装済み・テスト済み | CR-FLASH-TOP-CARD-SEEN | 同 `ObservationTest`・tests/log_audit.py |
| 番の 1 枚ドロー・いちばん上の参照（てつだうふり・［スパイ］）・山札を切る（切る前に印を消す。乱数は同じ） | 実装済み・テスト済み・対戦で確かめた | p.312・CR-FLASH-PROCEDURE | 同 `OperationTest` |
| 山札が 5 枚より少ないときのフラッシュ（FU1） | 裁定が未解決（使う前に止める） | UQ-STATED-COUNT-SHORT | 同 `ProcedureTest.test_short_decks_stop_before_use` |
| 2 枚目より下のおもてのカードの確かめ（FU2）・まとめて引く／途中から手札へ（FU3）・上に置く（FU4）・見てもどす（FU5）・向きのある場所へ移す（FU6） | 裁定が未解決（止める） | UQ-FLASH-FACE-UP-DECK | 同 `ObservationTest`・`OperationTest` |
| 分類していない、おもての山札を変える経路 | 未対応（`UNSUPPORTED_FACE_UP_DECK_PATH`） | — | — |
| 状態の保存（`face_up_deck`。形式 31。古い形式は拒否） | 実装済み・テスト済み | 7 章 | 同 `PersistenceTest` |
| ログの監査（ログから組み立てた印・観測）・対戦の組 v0.126 | 実装済み・テスト済み | 7 章・10 章 | 同 `AuditTest`・`--batch v0.126` |
| ヤドキング neo1-049・とりかえっこプリーズ PR1-027（持ち主・トレーナーへの反応） | 未対応（今回の範囲の外） | UQ-MIND-GAMES-OPTIONAL・UQ-MIND-GAMES-TRAINER-STEP・UQ-SWAP-PLEASE-OWNERSHIP | — |
| 外部照合（pcg-search.com・カードの画像・ガイドブック） | 原典未確認（kyuura の記録を再利用） | していない | — |

## v0.125: プクリンの最新の説明・てだすけ

[wigglytuff-helping-hand-v0.125.md](wigglytuff-helping-hand-v0.125.md)。写しの元・研究の基準は kyuura 134a664（移行の段 v0.125）。書き出しの形式は 30。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準の移行（b9e7cff → 134a664。data/cards.json は全欄が同じ。訂正なし） | 実装済み | kyuura 134a664 | tests/test_wigglytuff_helping_hand_v0_125.py `MigrationChainTest`・`AdoptionRecordTest` |
| 研究の対応表（論点 88 → 90。事例 11 件。移行の段は unregistered、登録のあとプクリンの 3 件は HH1・HH2・IF1 に結ぶ） | 実装済み | kyuura 134a664 | 同 `ResearchLinksTest`・`RegistrationTest` |
| ふくらむ（最新の説明 LD-ES1-027-ATK0 の全文と量 10 を結んだ登録。p.321 の 8 段階の -10・実際の使い手・期限・ベンチで消える・ダメージ以外の効果はそのまま） | 実装済み・テスト済み・対戦で確かめた | CR-INFLATE-LATEST・CR-INFLATE-DAMAGE-STEP（SUPPORTED） | 同 `InflateTest` |
| ふくらむの効果を相手の番の特殊能力のダメージに当てはめるか（IF1） | 裁定が未解決（止める） | UQ-NON-ATTACK-DAMAGE-MODIFIERS | 同 `InflateTest.test_power_damage_on_the_next_turn_stops` |
| ［てだすけ］（ベンチ限定・番ごとに 1 回・特殊能力のコイン・状態がちょうど 1 つのとき、その状態だけを回復） | 実装済み・テスト済み・対戦で確かめた | CR-HELPING-HAND-USE・LD-ES1-027-PWR0 | 同 `HelpingHandTest` |
| ［てだすけ］の対象 0 個（HH1）・2 個（HH2） | 裁定が未解決（宣言の前に止める） | UQ-CARD-USE-WITHOUT-TARGET・UQ-HELPING-HAND-CHOICE | 同（単体のテストだけ。正式な対戦では 2 個の場面は起こらなかった） |
| 回復で姿・最大 HP が変わる（処理の終わりの共通の経路。HP がダメージ以下になる場面は TK1） | 実装済み・テスト済み | CR-TRANSFORM-FROZEN-DURING-ACTION・UQ-TRANSFORM-REVERT-KNOCKOUT-TIMING | 同 `HelpingHandTest.test_cure_that_restores_a_transform_form` |
| のせた・写したカードの［てだすけ］（タケシのキュウコンのベンチの「ばける」は使える。両メタモンはベンチで変身しないので経路がなく、バトル場の宣言は未対応で止める） | 実装済み・テスト済み | v0.49・CR-TRANSFORM-COPIES-TOP-CARD | 同 `CopiedHelpingHandTest` |
| 状態の保存（ふくらむの効果の印 `non_attack_unresolved`。形式 30。古い形式は拒否）・［てだすけ］は既存の状態とログ | 実装済み・テスト済み | 6 章 | 同・tests/log_audit.py |
| 印刷の未読の字の扱い（訂正しない。データの誤りを挙動に影響しないとする採用は、その欄の最新の説明に処理がしたがうときだけ） | 実装済み・テスト済み | CC-ES1-027-P226・held_illegible_print | 同 `RegistrationTest`・scripts/check_research_links.py |
| ログの監査（［てだすけ］）・対戦の組 v0.125 | 実装済み・テスト済み | 11 章 | 同 `AuditTest`・`--batch v0.125` |
| ひかるバンギラス・怪電波マシーン・ファイヤー ES2-005／QSG-055（不足する枚数の結果・はかいのほのおの失敗の判定） | 未対応（今回の範囲の外） | UQ-STATED-COUNT-SHORT・UQ-DESTRUCTIVE-FIRE-FAILURE | — |
| 外部照合（pcg-search.com・カードの画像・ガイドブック） | 原典未確認（kyuura の記録を再利用） | していない | — |

## v0.124: 変身の共通ルール・すごいへんしん・わるいはどう

[super-transform-dark-pulse-v0.124.md](super-transform-dark-pulse-v0.124.md)。写しの元・研究の基準は kyuura b9e7cff（移行の段 v0.124）。書き出しの形式は 29。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準の移行（74b3ceb → b9e7cff。未登録の ES2-032 の文面の 1 字だけが変わった。転記の誤りの訂正を、同じ段の照合の記録と照らして受け付ける） | 実装済み | kyuura の台帳・画像の照合の記録 IMG-ES2-032。エンジンは画像を見ていない | `tests/test_super_transform_dark_pulse_v0_124.py` の `MigrationChainTest`・`SameStepCardCheckTest` |
| 研究の対応表（論点 79 → 88。事例 31 件。移行の段は unregistered・requires_unregistered・BX1・コードのない問い 3、登録のあとは停止コードに結ぶ） | 実装済み | kyuura b9e7cff | 同 `ResearchLinksTest`・`RegistrationTest` |
| 写したカードの特殊能力を持つ（TF1 の中心。持ち主は変身したポケモン。TF1 の残る部分・写すことを確かめていない実装は止める） | 実装済み・テスト済み・対戦で確かめた | CR-TRANSFORM-COPIES-TOP-CARD | 同 `CopiedPowerTest`・v0.49 のテストの書き直し |
| 名前と種類は両方（比べる名前・場での種類の集まり。1 匹として数える） | 実装済み・テスト済み | CR-TRANSFORM-NAME-AND-KIND | 同 `NameAndKindTest` |
| ベイビィに変身したメタモンにベイビィのルール（BX1 の中心）。ベイビィとたねで分かれる効果は BX2 | 実装済み・テスト済み | CR-TRANSFORM-BABY-RULE・UQ-TRANSFORM-BABY-AND-BASIC | 同・v0.114 のテストの書き直し |
| 処理のあいだは変身の状態を変えない（RX1 の中心）。処理の終わりに姿が変わってきぜつが変わるなら TK1 | 実装済み・テスト済み・対戦で確かめた | CR-TRANSFORM-FROZEN-DURING-ACTION・UQ-TRANSFORM-REVERT-KNOCKOUT-TIMING | 同 `FrozenFormTest`・v0.65・v0.94・v0.91 のテストの書き直し |
| 化石のメタモンの 6 色・8 色（払えるかが変わるときだけ TC1） | 実装済み・テスト済み・対戦で確かめた | UQ-TRANSFORM-ENERGY-COLOR-LIST | 同 `ClassicColorTest`・v0.72 のテストの書き直し |
| ［すごいへんしん］（両方の場から選ぶ・「うら」でもどる・同じ番に 1 回・次の番・もどる場面・進化しない・8 色で払う。SV1〜SV5） | 実装済み・テスト済み・対戦で確かめた | LD-ES2-032-PWR0・CR-SUPER-TRANSFORM-* | 同 `SuperTransformTest` |
| わるいぞうふく（自分のベンチの「わるい」ポケモンの数のコイン） | 実装済み・テスト済み・対戦で確かめた | CR-DARK-COSTUME-COINS・CR-DARK-POKEMON-CATEGORY | 同 `DarkCostumeTest` |
| ［わるいはどう］（自動。T／HT／HH → 0／10／20 を 6 段階。読み方で分かれる場面は DP1、2 匹以上は DF1） | 実装済み・テスト済み・対戦で確かめた | CR-DARK-PULSE-SCOPE・CR-DARK-PULSE-DAMAGE-STEP・UQ-DARK-PULSE-TIMING | 同 `DarkPulseTest`・`DarkPulseStopTest` |
| 状態の保存（`super_transform`・`frozen_forms`・続きの情報の `dark_pulse`。形式 29。古い形式は拒否）・観測の uid | 実装済み・テスト済み | 8 章 | 同・tests/log_audit.py |
| ログの監査（わるいはどうのコインと量）・対戦の組 v0.124 | 実装済み・テスト済み | 10 章 | 同 `AuditTest`・`--batch v0.124` |
| 2 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認（kyuura の画像の照合を再利用） | していない | — |

## v0.123: 名前の訂正の移行とウィンディ 3 枚

[arcanine-name-migration-v0.123.md](arcanine-name-migration-v0.123.md)。写しの元・研究の基準は kyuura 74b3ceb（移行の段 v0.123）。書き出しの形式は 28 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準の移行（2fe0bc0 → 74b3ceb。登録済みの 2 枚の名前だけが変わった。生成の値の誤り `generated_value_error` を、根拠が画像の照合・欄が name.ja・前後が違う文字列のときだけ受け付ける） | 実装済み | kyuura の台帳・画像の照合の記録（IMG-）。エンジンは画像を見ていない | `tests/test_arcanine_name_migration_v0_123.py` の `MigrationChainTest`・`GeneratedValueKindTest` |
| 採用の記録の名前と、「どちらが印刷の表記か」の報告事項の解決の追記（当時の照合の値は書き換えない） | 実装済み | FIX-PMCG1-019-NAME-JA・FIX-PMCG6-034-NAME-JA | 同 `AdoptionRecordTest` |
| 研究の対応表（論点 74 → 79。事例 25 件。登録したカードの事例で、場面に要るカードが未登録のものは `requires_unregistered`） | 実装済み | kyuura 74b3ceb の記録 | 同 `ResearchLinksTest` |
| 3 枚・ワザ 5 の登録（写しの組 pool_v0_123。印刷の文面。GD5-007 は PMCG6-034 と同じ登録の値、4 つは既存の型、いかりのほのおは新しい型）。今回の登録だけを外すと 1,355 枚 | 実装済み | kyuura データの採用 | 同 `RegistrationTest` |
| デッキの同じ名前（「ウィンディ」3 枚・「カツラのウィンディ」2 枚。2 つは別の名前。読み替え・正規化はしない） | 実装済み | CR-ARCANINE-PRINTED-NAMES（CONFIRMED） | 同 `DeckNameTest` |
| いかりのほのお（炎エネルギーカード 2 枚をワザの効果としてトラッシュ・目安 40 + 自分のダメージカウンター × 10。写したときは使い手で数える。レインボーは RB1） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・RUL-ENERGY-DISCARD-ATTACKS の範囲の読み方（v0.31 のほのおのあらしと同じ） | 同 `RageFlamesTest`・`--batch v0.123` |
| ほのおのあらし（GD5-007）・とっしん（IP2-032）・でんこうせっか（PR1-016）・ヒートタックル（GD5-007） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・既存の型 | 同 `ReusedAttacksTest`・`--batch v0.123` |
| 決定をまたぐ続き（トラッシュの選択）の複製・deepcopy・pickle・形式 28 の書き出し | 実装済み | 5 章 | 同 `RageFlamesTest` |
| 先読み（トラッシュの組み合わせ。上限 4,096・マチスの秘策 512 は変えない） | 確かめた | 8 章 | 同 `PreflightTest` |
| ログの監査（いかりのほのおのトラッシュの枚数・カードと、基本となるダメージ） | 実装済み・テスト済み・対戦で確かめた | 11 章 | tests/log_audit.py の `v123_problems`・同 `AuditTest` |
| 3 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認（kyuura の画像の照合を再利用） | していない | — |
| ナッシー[Exeggutor]（PR1-075・PR1-077）・ヤドキング neo1-049・フラッシュ ES2-035・とりかえっこプリーズ PR1-027・プクリン ES1-027 | 未実装（対象外） | UQ-BILINGUAL-NAME-GLOSS・UQ-MIND-GAMES-*・UQ-FLASH-FACE-UP-DECK・UQ-SWAP-PLEASE-OWNERSHIP・held_illegible_print | — |

## v0.122: アンノーンの併用・化石の進化履歴・退却時の反応

[unown-fossil-retreat-reactions-v0.122.md](unown-fossil-retreat-reactions-v0.122.md)。写しの元・研究の基準は kyuura 2fe0bc0 のまま（データの移行はない）。書き出しの形式は 28 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 13 枚・ワザ 17・特殊能力 8 の登録（写しの組 pool_v0_122。印刷の文面。説明文のない 7 つのワザは `DAMAGE_ONLY`、6 つは既存の型（数値・範囲も照らした）、残る 5 つのワザと 8 つの特殊能力は新しい型）。今回の登録だけを外すと 1,342 枚 | 実装済み | kyuura データの採用 | `tests/test_unown_fossil_retreat_reactions_v0_122.py` の `RegistrationTest` |
| ワザといっしょに 2 つ以上の力を使う宣言（`UseAttack.with_powers`。空なら辞書に書かない。併記・重なり・相手の発生元・使えない力は状態を変えずに拒否） | 実装済み | 3.1 節 | 同 `AngerAndXxxxxTest` |
| ［ANGER］（A のカウンター × 10。0 個でも使える。A 自身なら 2 段階、ほかは 6 段階。番の使用の記録は持たない）と［XXXXX］の併用 | 実装済み | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 |
| ［METAL df］（自分の場のアンノーン。ダメージを与えるポケモンの今のタイプが鋼） | 実装済み | 印刷の文面（CR-UNOWN-DF-* は M 自身の裁定として引かない） | 同 |
| 2 匹以上の［METAL df］で受けるダメージが読み方で変わる | 裁定が未解決（既存の DF1） | UQ-SELF-EXCLUDING-POWER-COPIES | 同 |
| ［UNDO］（バトル場のポケモンと重なり・ついているカードを手札に。ポケモンタワーでは止めない）・［WANT］（「おもて」でトレーナーカードを見せて手札に） | 実装済み | 印刷の文面 | 同 `UndoWantTest` |
| ［WANT］の対象なし・ポケモンタワーの場の回収の特殊能力 | 裁定が未解決（WT1・PW5） | — | 同 |
| 「なにかの化石」から進化したポケモン（4 つの読み方。化石に直接重ねた 1 進化は当たり、かかわりのないポケモンは当たらない） | 実装済み | 印刷の文面 | 同 `FossilEvolutionReadingTest` |
| 化石 → カブト → カブトプス・復活したカブト・それに重ねたカブトプス・化石の姿を写すメタモン | 裁定が未解決（FE3） | — | 同 |
| ［げんしのゆめ］（この番だけ、相手の対戦ポケモンへのダメージに 6 段階で +10。2 匹ならそれぞれ。同じカードが別のなにかの化石に重ねられてもう一度使えば 2 つ。その不変条件の内部エラーを直した） | 実装済み | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `PrimalDreamTest` |
| ［げんしのゆめ］の使ったポケモンの特殊能力が消えている・使ったポケモン自身のワザの段階 | 裁定が未解決（PM1・PM2） | — | 同 |
| ［かせきか］（選んでからコイン。「おもて」で進化カードをすべて手札に。なにかの化石のきぜつ）・［かせきのみちびき］（名前がちょうど「なにかの化石」） | 実装済み | 印刷の文面 | 同 `FossilizeTest`・`FossilGuideTest` |
| ［かせきか］・［かせきのみちびき］の対象なし | 裁定が未解決（FS1・GU1。FS1 は今のカードでは起こらない） | — | 同 |
| ［つるでひっぱる］（成功した「にげる」でベンチにもどったとき。相手プレイヤーが選ぶ。番ごとに 1 回。入れ替え・失敗した「にげる」では起こらない） | 実装済み | 印刷の文面 | 同 `VinePullTest` |
| ［つるでひっぱる］がはたらくかが「にげる」ときとベンチにもどったときで違う | 裁定が未解決（VL1） | — | 同 |
| みだれうち（相手プレイヤーが 3 回選ぶ配分。同じポケモンは合算して 1 回のダメージ。弱点・抵抗力なし） | 実装済み | 印刷の文面 | 同 `RandomStrikeTest` |
| 10まんボルト（すべてのエネルギーカードをワザの効果としてトラッシュ。0 枚なら基本となるダメージ 0）・きりもみアタック（自分へ 10。弱点・抵抗力なし）・いやなかふん・たかくとぶ／ドリルダイブ（次の自分の番のワザとにげるの禁止） | 実装済み | 印刷の文面・p.321 の 2 段階までの 0 以下 | 同 `RemainingAttacksTest` |
| 決定をまたぐ続き（2 つの力・相手の選択・選んでからのコイン・回収・配分）の複製・deepcopy・pickle・形式 28 の書き出し | 実装済み | 7 章 | 同 `SaveResumeTest` ほか |
| 観測: その番のうちに見えない場所にもどった発生源のカードの uid を、番の効果・色の効果の記録に書かない（正式な対戦で見つけた不具合の修正） | 実装済み・テスト済み・対戦で確かめた | 7 章 | 同 `SaveResumeTest.test_turn_effect_source_returned_to_hand_is_not_observed` |
| 先読み（A+X・みだれうち・いやなかふんの実際の分岐。上限 4,096・マチスの秘策 512 は変えない） | 確かめた | 8 章 | 同 `PreflightTest` |
| ログの監査（［ANGER］の数えたカウンターと段階、［UNDO］・［WANT］のベンチの文字、［つるでひっぱる］の時点と入れ替える側、みだれうちの選ぶ人、［げんしのゆめ］の効果、［かせきか］の選択と退化、6 章のワザ。v0.118 の［XXXXX］の監査の 2 段階で終えた計算の扱いも直した） | 実装済み・テスト済み・対戦で確かめた | 11 章・13 章 | tests/log_audit.py の `v122_problems`・同 `AuditTest`・`--batch v0.122` |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認（kyuura の画像の照合を再利用） | していない | — |

## v0.121: 手札からの登場とワザの使用条件

[hand-bench-attack-conditions-v0.121.md](hand-bench-attack-conditions-v0.121.md)。写しの元・研究の基準は kyuura 2fe0bc0（移行の段 v0.121）。書き出しの形式は 28 のまま。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| A0: なきごえを受けたポケモンが、はたらく番に効果を与えたポケモンへ与える特殊能力のダメージ（エレキッドの［わんぱくパンチ］。v0.120 までは内部エラー） | 裁定が未解決（GN1） | UQ-GROWL-NON-ATTACK-DAMAGE | `tests/test_hand_bench_attack_conditions_v0_121.py` の `GrowlPowerDamageTest` |
| 写しの元・研究の基準の移行（e519b99 → 2fe0bc0。写しの外の 13 枚だけが変わった。IP1-040 のなきごえは最新の説明） | 実装済み | kyuura の台帳・研究の記録 | 同 `MigrationTest` |
| 9 枚・ワザ 14・トレーナー 2 の登録（写しの組 pool_v0_121。なきごえ 3・おおいびきは最新の説明、ほかは印刷の文面。でんきショック 3 は既存の型） | 実装済み | kyuura データの採用 | 同 `RegistrationTest` |
| なきごえ（PR1-001・PR1-003・PR1-017）: 受けた相手のワザのダメージだけ p.321 の 2 段階で -10（選ばない） | 実装済み | CR-PIKACHU-GROWL-LATEST（CONFIRMED）・CR-PIKACHU-GROWL-OPPONENT-EFFECT（SUPPORTED） | 同 `GrowlTest` |
| おおいびき: ねむり状態でも宣言でき 30。起きていれば宣言のあとに失敗（こんらんのコインが先）。ねむりの禁止だけの免除 | 実装済み | CR-SLOWBRO-SNORE-WHILE-ASLEEP・CR-SLOWBRO-SNORE-AWAKE-FAILS（CONFIRMED）・CR-SLOWBRO-SNORE-ONLY-THIS-ATTACK（SUPPORTED） | 同 `SnoreAndYawnTest` |
| ほかのカードのワザとしてのおおいびき | 裁定が未解決（HC9・SQ1） | UQ-COPIED-ATTACK | 同 |
| おおあくび: 自分と相手をねむり（おたがいがねむりのポケモンチェックは既存の問い） | 実装済み | 印刷の文面 | 同 |
| でんじほう・ロックオン（コインは投げ、「うら」でも失敗しない。受けた相手がはなれたら消える） | 実装済み | 印刷の文面 | 同 `LockOnBoltTest` |
| ロックオンを受ける相手が効果を受けない状態 | 裁定が未解決（LO1） | — | 同 |
| でんじほうを、ダメージ・効果を受けない相手（バリアーなど）に使う | 裁定が未解決（既存の HC3。失敗のコインのあとの要素がどれも相手へのもの） | 8.2 節 | tests/test_barrier_resume_coin_bonus_v0_34.py の型の分類 |
| じごくのほのお（悪エネルギーカードがなければ追加の効果だけがなくなる） | 実装済み | 印刷の文面 | 同 `DarkFireTest` |
| じごくのほのおでトラッシュする悪エネルギーの「+10」 | 裁定が未解決（DK1） | — | 同 |
| だいらんとう（場のポケモン全員に 1 枚ずつ。面と個体の対応。並びは実装上の順番） | 実装済み | 印刷の文面・CR-UNOWN-DF-SOURCE-TYPE（SUPPORTED） | 同 `BattleFrenzyTest` |
| ぶきみなとおぼえ・ちょうはつ（空きがなければ見る前に失敗・候補なしは何もしない・選ぶ人と持ち主・出した個体の入れ替え・手札を公開しない） | 実装済み | 印刷の文面 | 同 `HandBenchTest` |
| ワザで手札から出したときの反応・特殊能力を止める効果・場に出たときの特殊能力 | 裁定が未解決（HB1） | — | 同 |
| ボロのつりざお（HH ポケモンのカード・TT トレーナーカード・HT 回収なし） | 実装済み | CR-BORO-ROD-COIN-RESULTS・CR-BORO-ROD-POKEMON-CARDS（CONFIRMED） | 同 `TrainerTest` |
| ボロのつりざおのトラッシュに片方・両方の面の候補がない | 裁定が未解決（OR1） | UQ-CARD-USE-WITHOUT-TARGET | 同 |
| カスミのてあて（今の名前がラプラスの 1 匹から 0〜3 個） | 実装済み | 印刷の文面 | 同 |
| カスミのてあての相手の場のラプラス・自分の場にダメージカウンターののったラプラスがいない | 裁定が未解決（MQ1・MQ2） | — | 同 |
| だいらんとうの先読み（12 匹は試す結果 4,095 で上限の内側。使い手がこんらん状態で 12 匹なら上限を超える。v0.455 で、同じ条件の控えのコインをまとめた） | エンジンの制限（`UNSUPPORTED_PREFLIGHT_LIMIT`） | 先読みの上限 4,096 は変えない（8.1 節・14 章） | 同 `BattleFrenzyTest` |
| ログの監査（でんじほうのコインと失敗・ロックオンの受けた相手と番、おおいびきの宣言のときのねむり、だいらんとうの対象とコイン、ぶきみなとおぼえ・ちょうはつの見る順番と選ぶ人と出した個体、カスミのてあての対象を、印刷の文面とログから組み立てた場で照らす。こんらんなどでワザが起きなかった窓は確かめない） | 実装済み・テスト済み・対戦で確かめた | 13 章 | tests/log_audit.py の `v121_problems`・同 `AuditTest`・`--batch v0.121` |

## v0.120: 化石の復活と仮想ワザの供給

[fossil-basic-virtual-attacks-v0.120.md](fossil-basic-virtual-attacks-v0.120.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。書き出しの形式は 28。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| A0: ナツメのESPのやり直しを聞いたワザを決定をまたいで運ぶ（`esp_asked`）。宣言したワザのコインで聞いたあとの、自分のワザとして使った別のワザのコインのやり直しは選ぶと止める（宣言の前の先読みの内部エラーを直した） | 実装済み・テスト済み | 印刷の文面・v0.66 | test_fossil_basic_virtual_attacks_v0_120.py `EspCopiedAttackCoinsTest` |
| ESPのやり直しが、自分のワザとして使った別のワザのコインにも当たるか（EC1） | 裁定が未解決 | — | 同 `EspCopiedAttackCoinsTest` |
| 11 枚・ワザ 15・特殊能力 5・トレーナー 1 の登録（写しの組 pool_v0_120。印刷の文面のまま。ソーラービーム・はたくは `DAMAGE_ONLY`、6 つのワザは既存の型、残る 7 つのワザと 5 つの特殊能力・たまごの化石は新しい型） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | 同 `RegistrationTest` |
| ワザの持ち方の支払うポケモン（`AttackOption.payer`）・許可を与えるポケモン（`grantors`）。［げんしのきおく］（おたがいの進化ポケモンの対戦ポケモンが、すぐ下のカードのワザを使う）・［にんぎょうつかい］（バトル場のピッピ人形がスリーパーのワザを使い、スリーパーが払う）・［ものまね］（バトル場のウソッキーが相手の対戦ポケモンのワザを使う） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.49 | 同 `PermissionRouteTest` |
| ゆびをふる・おおきくゆびをふる（コインの「おもて」のあとに選ぶ。コストはいらない）・サイコデュープ（合わせた 1 つの支払い）・りゅうのいでんし（実際の重なりの進化前のカード） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.31 | 同 `CopyChosenAttackTest` |
| 2 進化のいちばん下のカードのワザ（PE1）・りゅうのいでんしで選ぶワザの条件（PE2）・許可で使えるワザを「持っているワザ」として選ぶ（VP1） | 裁定が未解決（選べるが選ぶと止める） | — | 同 `CopyChosenAttackTest`・`PermissionRouteTest` |
| 進化カードを進化元を重ねずに出して場ではたねポケモンとしてあつかう（`basic_entry`・`field_stage`）・［なかまのふっかつ］・［かせきのふっかつ］・たまごの化石・印刷の名前での進化・きぜつ | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P310-EVOLUTION・GR-2000-P315-EVOLVED-BABY | 同 `FossilRevivalTest` |
| 退化で、たねとしてあつかった進化カードがまたいちばん上になる（FE1）・たまごの化石で手札から出すカードと［ヒートプレート］（FE2）・［へんしん］の相手がたねとしてあつかう進化カード（TF3） | 裁定が未解決 | — | 同 `FossilRevivalTest` |
| しんかのほうし（選んだポケモンごとに山札から進化、山札を切るのは 1 回。0 匹は HC5）・たつまき（「おもて」の数のトラッシュ・すべて「うら」で失敗・不足は FC1）・ちからをあわせる（ベンチの名前の完全一致） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.309・p.323 | 同 `AttackMechanicsTest` |
| 書き出しの形式 28（`basic_entry`）・古い形式の拒否・観測（`basic_entry`・`payer`・`grantors`・見せない決定）・再開 | 実装済み・テスト済み | 8 章 | 同 `SaveAndObservationTest` |
| ログの監査（選ぶワザの範囲・コイン・合わせた支払い、許可で使うワザの持ち方と支払い、復活とたまごの化石の山札、場の分類、たつまき・ちからをあわせる・しんかのほうしを、印刷の文面とログから組み立てた場で照らす） | 実装済み・テスト済み・対戦で確かめた | 11 章 | tests/log_audit.py の `v120_problems`・同 `AuditTest`・`--batch v0.120` |
| 未対応の数（全対象 44・neo 11・拡張パック以外 33） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| メタモン ES2-032（［すごいへんしん］は別のまとまり） | 未対応（登録していない） | — | 同 `RegistrationTest` |
| 11 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.119: 受けるダメージの選択・どくとねむり・場の効果

[damage-reactions-poison-sleep-v0.119.md](damage-reactions-poison-sleep-v0.119.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。書き出しの形式は 27。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 11 枚・ワザ 13・特殊能力 7 の登録（写しの組 pool_v0_119。印刷の文面のまま。かいてんアタックは `DAMAGE_ONLY`、6 つのワザは既存の型（スピードスターは全文 1 通りを加えた）、残る 6 つのワザと 7 つの特殊能力は新しい型） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | test_damage_reactions_poison_sleep_v0_119.py `RegistrationTest` |
| ［シェルアーマー］（受けるポケモンの持ち主が、ダメージを確定する前に使うかを選ぶ 8 段階の「-10」。使わない最終ダメージが 0 以下・ねむり・マヒ・こんらん・特殊能力が消えているときは聞かない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `ShellArmorTest` |
| 使わない最終ダメージが 8 段階の順番で 0 にも 0 より大きくもなる（AM1） | 裁定が未解決 | — | 同 `ShellArmorTest` |
| 返す効果のダメージの中で［シェルアーマー］の決定を出す | 未対応（`UNSUPPORTED_DAMAGE_OPTION_ELEMENT`） | — | 同 `ShellArmorTest` |
| ［かたいから］（8 段階の `SET_IF_AT_MOST`。1〜40 → 10。鋼エネルギー（7 段階）でしきい値をまたぐ）・スピードスター（受けるポケモン自身の効果を除く） | 実装済み・テスト済み・対戦で確かめた（鋼エネルギーでしきい値をまたぐ場面と、スピードスターが受けるポケモン自身の効果を除く場面は単体のテストだけ） | 印刷の文面・p.321 | 同 `HardShellTest`・`SwiftTest` |
| 0 以下のダメージに［かたいから］を当てはめるか（HS1） | 裁定が未解決（結果が変わるときだけ） | — | 同 `HardShellTest` |
| 上限なしコインの組（`head_classes`・`bonus_classes`）の 8 段階の効果 | 実装済み・テスト済み | 4 章 | 同 `UnboundedClassesTest` |
| どくどくエキス（カウンターの数を倍にするどく。`Poison.multiplier`）・［ポイズンミスト］（記録・期限・特殊状態・中断）・共通の問い合わせ `poison_check_amount`（実際の処理と事前の確かめ） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.322・p.323・v0.78 | 同 `ToxicPoisonTest`・`PoisonMistTest` |
| どくの量の当てはめる順番（PO1）・使う前からのどく（PO2）・中断した［ポイズンミスト］（PO3） | 裁定が未解決（量が変わるときだけ。ポケモンチェックの前に対戦を止める） | — | 同 `PoisonMistTest` |
| ［ふかいねむり］（ねむりのコイン 2 枚・すべて「おもて」で回復）・ひきずりこむ（ダメージの前の任意の入れ替え・ねむり） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.323・v0.94 | 同 `DeepSleepTest`・`PullInTest` |
| どくをだす（次の相手の番、相手のワザのダメージを受けたら、きぜつしても、相手をどく・相手の控え全員に 10）・ガスばくはつ（きぜつ・サイド・昇格をまたぐかわりに出てくる対戦ポケモンへのどく） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.322〜p.324 | 同 `SecretePoisonTest`・`GasExplosionTest` |
| 「どくをだす」の「相手」が 2 つの読み方で違う（PX1） | 裁定が未解決（今の写しでは起こらない） | — | — |
| ［いあつ］（相手の場のベイビィポケモンのワザ・特殊能力とその効果を消す。ルールのコインは消えない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・CR-BABY-RULE-NOT-POWER | 同 `ScareTest` |
| ［いあつ］と相手のベイビィポケモンの効果の循環（IA1） | 裁定が未解決 | — | 同 `ScareTest` |
| ［アレルギーほうし］（トラッシュのカードを動かすワザ・特殊能力の部分を経路ごとに起こさない。トレーナー・スタジアム・エネルギー自身の効果・数えることは当たらない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・8 章 | 同 `AllergySporesTest` |
| 効果を受けないトラッシュのカードだけを決めるコイン（AP1）・効果がすべて起こらない宣言する特殊能力（AP2） | 裁定が未解決 | — | 同 `AllergySporesTest` |
| ［めいれい］（ワザの宣言といっしょ。名前の完全一致。6 段階の +10。使った記録を持たない）・なぞのこうせん（次の相手の番の自分の場の「水」の弱点なし）・いたみわけ（カウンター） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.321 | 同 `CommandTest`・`MysteryBeamAndPainSplitTest` |
| ［めいれい］のワザにほかのダメージの要素がある（MD1） | 裁定が未解決（今の写しでは起こらない） | — | — |
| ログの監査（v0.119 のワザ・特殊能力の処理とどくの量を、印刷の文面とログから組み立てた場・コイン・カードの動きで照らす。v0.34 から届いていなかったどくの量の確かめを直した） | 実装済み・テスト済み・対戦で確かめた | 11 章 | tests/log_audit.py の `v119_problems`・同 `AuditTest`・`--batch v0.119` |
| 未対応の数（全対象 55・neo 18・拡張パック以外 37） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| プクリン ES1-027（［ふくらむ］の文面の確認待ち） | 未対応（登録していない） | — | test_damage_reactions_poison_sleep_v0_119.py |
| 11 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.118: 上限なしコイン・攻撃時の能力・回復の配分

[unbounded-coins-heal-allocation-v0.118.md](unbounded-coins-heal-allocation-v0.118.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ナツメのESPと「うら」が出るまで投げるコイン（A0。一まとまりのあとに 1 回だけ聞き、やり直すなら最初から投げ直す。v0.66 の「起こらない」の前提の誤りを直した） | 実装済み・テスト済み | v0.66 の ES0〜ES4 の範囲のまま | test_esp_until_tails_v0_118.py |
| 9 枚・ワザ 14・特殊能力 3 の登録（写しの組 pool_v0_118。印刷の文面のまま。めざめるパワー・はっぱカッター・ひっかくは `DAMAGE_ONLY`、4 つのワザは既存の型、残る 7 つのワザと 3 つの特殊能力は新しい 10 の型） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | test_unbounded_coins_heal_allocation_v0_118.py `RegistrationTest` |
| まるもうけ（「うら」が出るまでのコインの「おもて」の数だけ、引けるだけ引く。山札がなくなっても負けにしない。引いたカードは持ち主だけ） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.312 | 同 `WindfallTest` |
| ［XXXXX］（ワザの宣言といっしょに使う。使い手の今の姿が「アンノーン」で「めざめるパワー」。追加は発生源がワザを使うポケモンなら 2 段階・ほかは 6 段階。ほかのアンノーンX の使用の記録） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `XPowerTest`・`XClassesTest` |
| ［XXXXX］とワザの要素より先に投げるほかのコインの順番（XP1） | 裁定が未解決 | — | 同 `XPowerTest` |
| スミでっぽう（色を問わない多いエネルギー）・しめつづける（「おもて」マヒ・「うら」次の相手の番の「にげる」エネルギー +1）・わるわるMAX（相手の場のエネルギーの個数のコイン）・さいあくかふん・まるまるアタック・マッハひこう・トリプルずつき | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.321・p.323 | 同 `InkShotTest`・`ConstrictTest`・`DarkMaxTest`・`WorstPollenTest`・`FlightTest` |
| ふしぎなかおり（お互いのコイン・「おもて」のプレイヤーごとの自分の場の配分。v0.225 から、相手の配分の先にバリアーで守られたポケモンを入れない。[v0.225](heal-barrier-candidates-v0.225.md)。v0.226 から［ひかりのはどう］で守られたポケモンも同じ。[v0.226](heal-light-pulse-guard-v0.226.md)）・ごくらくかふん（選んだ控えと自分から、それぞれ 2 つまで） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P320-RECOVERY | 同 `WonderAromaTest`・`BlissPollenTest` |
| とりのぞけるのに 0 個（HZ1） | 裁定が未解決（その答えだけを止める） | — | 同 `WonderAromaTest`・`BlissPollenTest` |
| 配分の数と先読み（片側 84 組・両側 7,056 組。順に扱い、宣言の前ははじめの組だけ・ほかは決定を出すときに答えごとに試す。上限 4,096 は増やさない） | 実装済み・テスト済み | v0.94 の答えごとの先読み | 同 `WonderAromaTest` |
| ［トランスポート］・［じくうへんかん］（せまいジムの場に出た時の決定をふくむ）・エアロウイング（のぞむならのコイン） | 実装済み・テスト済み・対戦で確かめた（せまいジムの決定は単体のテストだけ） | 印刷の文面・v0.57 | 同 `TransportTest`・`TimeShiftTest`・`AeroWingTest` |
| 山札も手札もない［トランスポート］（TN1）・トラッシュにスタジアムのない［じくうへんかん］（SX1）・もどったスタジアムの再使用（SX2） | 裁定が未解決 | — | 同 `TransportTest`・`TimeShiftTest` |
| ログの監査（14 のワザ・3 の特殊能力の処理を、印刷の文面とログから組み立てた場・コイン・カードの動きで照らす） | 実装済み・テスト済み・対戦で確かめた | 11 章 | tests/log_audit.py の `v118_problems`・`--batch v0.118` |
| 未対応の数（全対象 66・neo 24・拡張パック以外 42） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| ひかるバンギラス・怪電波マシーン・ファイヤー ES2-005／QSG-055（UQ-STATED-COUNT-SHORT） | 未対応（裁定調査待ち） | — | — |
| 9 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.117: 場の移動・にげる時の反応・条件付きの特殊能力

[retreat-return-active-powers-v0.117.md](retreat-return-active-powers-v0.117.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| マチスの秘策のうらのカードを 1 枚だけ指定するコマンドを、公開のカードの一覧で決まる回数ですべて確かめる（A0。今は 523 回。上限 512 は 2 枚目の割り当てが要るコマンドだけ） | 実装済み・テスト済み | v0.68 の範囲と試す順のまま | test_secret_plan_single_identity_v0_117.py・test_catalog_contract.py |
| 13 枚・ワザ 18・特殊能力 8 の登録（写しの組 pool_v0_117。印刷の文面のまま。めざめるパワー・つつくは `DAMAGE_ONLY`、8 つのワザは既存の型、残る 7 つのワザと 8 つの特殊能力は新しい 12 の型。［でんせつのからだ］の 3 枚は実装の値を共有） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | test_retreat_return_active_powers_v0_117.py `RegistrationTest` |
| ［CHASE］（相手の「にげる」で、持ち主のコインの「おもて」ならにげたポケモンにダメージカウンター 1 個。ダメージではない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P320-COUNTER-MOVE | 同 `ChaseTest` |
| おいうち（次の相手の番の「にげる」で、ベンチにもどったポケモンに効果を与えたワザの分類の 10 ダメージ。効果は入れ替えの前に写す） | 実装済み・テスト済み（対戦では効果を与えて消えるまでと RR1 の停止。「にげる」のダメージは単体のテストだけ） | 印刷の文面・p.321 | 同 `PursuitTest` |
| 「にげる」の反応の時点（RR1）・同じ時点の反応の順番（［おとしあな］・まきびしなど。番のプレイヤーが決める）・扱えない処理（`UNSUPPORTED_PURSUIT_DAMAGE_REACTION`） | 裁定が未解決（RR1）・実装済み（順番）・エンジンの未対応 | GR-2000-P325-SAME-TIMING | 同 `ChaseTest`・`PursuitTest`・`ReactionOrderTest` |
| ［でんせつのからだ］（バトル場でスタジアム以外のトレーナーの効果を受けない・一部だけが止まる効果は残りを続ける・ついているトレーナーをコマンドの終わりにトラッシュ） | 実装済み・テスト済み・対戦で確かめた（対戦では LB1・LB2 の停止 636・一部だけが止まる効果 10・ついていたトレーナーのトラッシュ 1） | 印刷の文面 | 同 `LegendBodyTest` |
| トレーナーの対象にできるか（LB1。v0.250 から、学習装置はきぜつする対戦ポケモンの［でんせつのからだ］がはたらいていれば決定を出さない。[v0.250](exp-all-legend-body-v0.250.md)）・まきちらせ!ベトベトガスとの循環（LB2）・決定を待つあいだのトラッシュ（`UNSUPPORTED_LEGEND_BODY_PENDING_DISCARD`） | 裁定が未解決・エンジンの未対応 | — | 同 `LegendBodyTest` |
| ［QUICKEN］（使った記録・つぎの相手の番の「アンノーン」全員の防護）・発生源の力が消えた場合（QK1） | 実装済み・テスト済み・対戦で確かめた（QK1 は単体のテストだけ） | 印刷の文面 | 同 `QuickenTest` |
| ［ときわたり］（相手のワザのダメージで HP 以上になったとき、きぜつの判定の窓の始めのコインで山札にもどる）・時点（TW1）・重なり（TW2） | 実装済み・テスト済み・対戦で確かめた（TW2 は単体のテストだけ） | 印刷の文面 | 同 `TimeTravelTest` |
| もちさる・ぱっときえる（場をはなれたあとも続く処理・行き先）・ESP（ES4）・ほかのカード（VH1） | 実装済み・テスト済み・対戦で確かめた（ES4 は単体のテストだけ。今の写しで届く経路は見つけていない） | 印刷の文面・v0.36 | 同 `TakeAwayTest`・`VanishTest` |
| ［きしかいせい］（2 段階で「120」）・［かえるのうた］（2 段階の +40）・いかく（NB1）・サイキックダメージ・メガフレイム・クリスタルウェーブ | 実装済み・テスト済み・対戦で確かめた（［きしかいせい］の「120」は単体のテストだけ） | 印刷の文面・p.321・NB1・RB1 | 同 `DamagePowersTest`・`OtherAttacksTest` |
| ログの監査（18 のワザ・8 の特殊能力の処理を、印刷の文面とログから組み立てた場・コイン・カードの動きで照らす） | 実装済み・テスト済み・対戦で確かめた | 12 章 | tests/log_audit.py の `v117_problems`・`--batch v0.117` |
| 未対応の数（全対象 75・neo 28・拡張パック以外 47） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| 13 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.116: エネルギーの付け替え・ついた時の効果・付属カードの回収と退化

[energy-movement-attachment-devolution-v0.116.md](energy-movement-attachment-devolution-v0.116.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 13 枚・ワザ 25 の登録（写しの組 pool_v0_116。印刷の文面のまま。はねる・ちょうねんりきは `DAMAGE_ONLY`、6 つは既存の型、17 は新しい 14 の型。ユンゲラー ES3-020・QSG-027 は登録の値を共有） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | test_energy_movement_attachment_devolution_v0_116.py `RegistrationTest` |
| ついた時に発動する持続効果（しこみどく・エナジーショック。`StatusOnEnergyAttach`。次の相手の番、手札・山札・トラッシュから新しくついたカードごとにどく・マヒ） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面 | 同 `AttachTriggerTest`・`AttachRoutesTest` |
| 同じ時点の反応の順番（なんでもなおし配合エネルギー・［ほのおでかいふく］とマヒ。番のプレイヤーが決める） | 実装済み・テスト済み（対戦では手札からの順番の決定の場面だけ） | GR-2000-P325-SAME-TIMING | 同 `AttachOrderTest` |
| 場のつけ替え・［エネエネ］が「ついたとき」に当たるか（AT1）・手札からでない経路のマヒと［ほのおでかいふく］（`UNSUPPORTED_ATTACH_TRIGGER_ORDER`） | 裁定が未解決（AT1）・エンジンの未対応（順番） | — | 同 `AttachRoutesTest`・`AttachOrderTest` |
| 手札・トレーナーの効果の進化の禁止（やみのしょくしゅ。`EvolutionLock`。ワザ・特殊能力の効果の進化は止めない） | 実装済み・テスト済み・対戦で確かめた（対戦では効果を与えて消えるまで。はたらく番の進化の試みは単体のテストだけ） | 印刷の文面 | 同 `DarkTentacleTest` |
| エネルギーの付け替え（バトンタッチ・エナジーサイクル・エナジーコントロール）・付属カードを持ち主の手札に（ツイスター） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・CR-TRANSPARENCY-ENERGY-BOMB（T36）・CR-ENERGY-TRANS-NOT-ATTACHMENT | 同 `BatonPassTest`・`EnergyCycleTest`・`EnergyControlTest`・`TwisterTest` |
| 退化（げんしのしずくは相手の山札へ・さいせいはたねポケモンへ）・よびもどす・はらだいこ・トランスダメージ・エナジーさいせい・クロスアタックなど | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P320-COUNTER-MOVE・NB1・NB2・DV5・FC1・HC1・CX1 | 同 `PrimalDropTest`・`RegenerateTest`・`CallBackTest`・`BellyDrumTest`・`TransDamageTest`・`SimpleAttacksTest`・`EspAndPsychoLinkTest` |
| ログの監査（25 のワザの処理を、印刷の文面とログから組み立てた場・コイン・カードの動きで照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v116_problems`・`--batch v0.116` |
| 未対応の数（全対象 88・neo 35・拡張パック以外 53） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| 13 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.115: 場・ベンチへのダメージ、対象ごとのコイン、ダメージの配分

[spread-damage-allocation-v0.115.md](spread-damage-allocation-v0.115.md)。写しの元・研究の基準は kyuura e519b99 のまま（データの移行はない）。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 13 枚・ワザ 22 の登録（写しの組 pool_v0_115。印刷の文面のまま。ロケットずつき・ころがるは `DAMAGE_ONLY`、7 つは既存の型、13 は新しい型。ES3-029 の「抵抗カ」は写しのまま） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し | test_spread_damage_allocation_v0_115.py `RegistrationTest` |
| 複数の対象へのダメージ（受けるポケモンごとの量 `value_for`・タイプでしぼる `exclude_type`・エネルギーカードでしぼる `energy_cards`。しょうげきは・すなあらし・サイコスプラッシュ・ばくれつしんか） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.320 | 同 `ShockWaveTest`・`SandstormTest`・`PsychoSplashTest`・`ExplosiveEvolutionTest` |
| 対象ごとのコイン（なぎたおす。相手の控え → 自分の控えに 1 匹 1 枚、面と個体を対応させる。自分の控えのアンノーンの［DARK df］も当てはめる） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・CR-UNOWN-DF-SOURCE-TYPE（SA-R1） | 同 `MowDownTest` |
| ダメージの配分（決定 `ALLOCATE_DAMAGE`。得た単位をすべて配り、同じポケモンへの単位は 1 回のダメージに合算。ウォーターボム・がんせきくだき・ロックブラスト） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面 | 同 `AllocationTest` |
| 条件つきで続けて投げるコイン（`ContinueOnHeads`。びっくりサンダーの T・HT・HH）と、そのナツメのESPのやり直し（まとまりを投げ終えたあとに 1 回だけ聞き、最初から投げ直す） | 実装済み・テスト済み・対戦で確かめた（ESPのやり直しは、直接作った盤面に通常の操作でESPをつけた単体のテストだけ） | 印刷の文面・v0.66 | 同 `SurpriseThunderTest` |
| やまくだき・ぶんなげる・ちていいどう・いしなだれ・しめつける・だんがんタックルなど | 実装済み・テスト済み・対戦で確かめた | 印刷の文面 | 同 `MountainSmashTest`・`HurlTest`・`EarthMoveTest`・`RockSlideTest`・`BindTest`・`CopiedUseTest` |
| ロックブラストの選べるのに 0 枚（RKB1）・いしなだれで相手の対戦ポケモンを選ぶ（SLD1） | 裁定が未解決（選べるが選ぶと止める。SLD1 は控えがいなければ宣言の前に止める） | — | 同 `AllocationTest`・`RockSlideTest` |
| 先読みの上限を超える場面（ESPのあるなぎたおすでおたがいの控え 6 匹以上・タケシのサイドンのいるなぎたおすで多くの控え・印刷の違う闘エネルギーカードが多くついたロックブラスト） | エンジンの未対応（`UNSUPPORTED_PREFLIGHT_LIMIT`。上限は増やしていない） | docs 5.2 節の実測 | 同 `SurpriseThunderTest`・`MowDownTest`・`AllocationTest` |
| ログの監査（22 のワザの処理を、印刷の文面とログから組み立てた場・コイン・カードの動きで照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v115_problems`・`--batch v0.115` |
| 未対応の数（全対象 101・neo 42・拡張パック以外 59） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| 13 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（エンジンは画像を見ていない） | していない | — |

## v0.114: ベイビィポケモン 13 枚・ベイビィの共通のルール・ベイビィからの進化

[baby-rules-evolution-v0.114.md](baby-rules-evolution-v0.114.md)。作業は、写しの元・研究の基準の移行（kyuura 73a1690 → e519b99。カードの登録・挙動は変えない）・ナツメのESPのやり直しのあとの
入れ替えの結果の限定した修正・ベイビィ 13 枚と共通の処理の 3 つのコミットに分けた。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準の移行（段 v0.114。v0.97 の段の `to` を 73a1690 に固定。写しの 1,250 枚の値は同じ） | 確かめた | kyuura 73a1690 → e519b99 の差分 | test_baby_rules_evolution_v0_114.py `MigrationTest` |
| ESPのやり直しのあとの入れ替えの結果（からめとる）を運ぶ（`switched_results`。運べない種類は `UNSUPPORTED_ESP_CONTINUATION`） | 実装済み・テスト済み（直接作った盤面） | v0.66・v0.113 の 9.2 節 | 同 `EspSwitchContinuationTest` |
| 13 枚の登録（写しの組 pool_v0_114。印刷の段階 baby・進化先 `evolves_to`・ベイビィのルールの文を明示した欄で読む。ワザのないエレキッド・ププリンも使える） | 実装済み・テスト済み・対戦で確かめた | kyuura e519b99 の写し・CR-BABY-WITHOUT-ATTACKS | 同 `BabyRegistrationTest` |
| デッキ・最初の手札・対戦準備・ベンチ（ベイビィポケモンカードかたねポケモンカード。どちらもないときだけ切り直す） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P308-BABY-SETUP・GR-2000-P309-BABY-BENCH | 同 `DeckSetupTest` |
| ベイビィポケモンのルールのコイン（宣言のあと・説明の処理の前。「うら」ならワザの失敗で番は終わる。特殊能力ではない・ESPのやり直しの対象でない） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P314-BABY-RULE・CR-BABY-RULE-COIN・CR-BABY-RULE-COIN-STEP・CR-BABY-RULE-NOT-POWER | 同 `BabyRuleTest` |
| ルールのコインと手順 4・5 の順番（BQ1）・クチバシシティジム（VM1）・変わり身の術（NT1）・トラッシュの時点（HC1）・ベイビィの姿のメタモン（BX1） | 裁定が未解決（コインの前に止める） | UQ-ATTACK-PRE-DAMAGE-COIN-ORDER など | 同 `BabyRuleTest` |
| ベイビィからの進化（進化先の名前のたねポケモンカード。制限は進化カードと同じ）・重なり・場の分類（ベイビィから進化したたねポケモンは進化ポケモン）・退化 | 実装済み・テスト済み・対戦で確かめた | GR-2000-P310-BABY-EVOLUTION・GR-2000-P313-POKEMON-COMPOSITION・GR-2000-P315-EVOLVED-BABY・CR-NEUTRAL-SHIELD-EVOLVED-BABY・CR-DEVOLUTION-SPRAY-EVOLVED-BABY | 同 `BabyEvolutionTest` |
| ［ヒートプレート］とベイビィの進化（HP2） | 裁定が未解決（止める） | — | 同 `BabyEvolutionTest` |
| カードの説明の「たねポケモン」「進化カード」の範囲（ネオより前の説明はベイビィをたねポケモン・ベイビィの上のたねポケモンカードを進化カードとあつかう。登録 `TEXT_ERAS`） | 実装済み・テスト済み | GR-2000-P325-PRE-NEO-BABY | 同 `TextEraTest` |
| neo の説明の「たねポケモン」（NB1）・「進化カード」（NB2）にベイビィをふくむか | 裁定が未解決（結果が変わる場面だけ止める） | UQ-NEO-TEXT-BABY-CATEGORIES | 同 `TextEraTest` |
| 11 のワザ（モクモク・パチパチ・ピピピ・スマッシュパンチ・サイコキッス・いっしょにあそぼ・パンチ・はたく・ピッピッ・おやすみのうた・なげキッス） | 実装済み・テスト済み・対戦で確かめた（サイコキッスで特殊エネルギーをもどす場面は単体のテストだけ） | 印刷の文面 | 同 `BabyAttackTest` |
| ［わんぱくパンチ］（v0.242 から弱点・抵抗力を計算せず、Z9 で止めるのは相手のバトル場がうらのカードのときだけ）・［じっとみる］ | 実装済み・テスト済み・対戦で確かめた | 印刷の文面 | 同 `BabyPowerTest` |
| 「特殊能力」を持っているポケモンに、特殊能力がすべてほかの効果で消えているポケモンをふくむか（HV1） | 裁定が未解決（止める） | — | 同 `BabyAttackTest` |
| ログの監査（ルールのコインの有無・位置・面・失敗と、13 枚の処理をログから組み立てた場で照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v114_problems`・`--batch v0.114` |
| 未対応の数（全対象 114・neo 50・拡張パック以外 64） | 確かめた | kyuura data/engine_targets.json（e519b99）から今の登録を差し引いた数 | test_catalog_contract.py |
| 13 枚の外部照合（pcg-search.com）・カードの画像 | 原典未確認（画像を見たのは kyuura の IMG- の記録。エンジンは見ていない） | していない | — |

## v0.113: 可変枚数のコインと、山札の検索・つける・場全体のトラッシュの 6 枚

[variable-coins-search-attachments-v0.113.md](variable-coins-search-attachments-v0.113.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 6 枚・ワザ 11 の登録（写しの組 pool_v0_113。印刷の文面のまま。おうふくビンタは既存の `CoinFlipDamage(2, 10)`、つめできりさくは `DAMAGE_ONLY`、残る 9 つは新しい型。PR1-078 のレベルの欠けは補わない） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_variable_coins_search_attachments_v0_113.py `RegistrationTest` |
| コインの枚数の生成元（`Coin.per_pokemon`。お互いの場・自分のベンチの名前。数だけの範囲はうらのカードを 1 匹に数え、名前でしぼる範囲は FD1）・「おもて」の数でまとめる先読み（3 つの方法で同じ）・コインと無効化の関係 | 実装済み・テスト済み | GR-2000-P312-FIELD・v0.35・v0.39〜v0.49・v0.34 | 同 `CoinSourceTest` |
| みんなでおどる（お互いの場のポケモンの数のコイン → H 以下の基本エネルギーカードを見せて手札に。0 枚は選べる・H = 0 でも切る・候補がなくても H が正なら決定を出す） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.85・v0.84 の A3 | 同 `SquaredanceTest` |
| ゆうでん（20 のあと 3 枚のコイン → H 枚ちょうどの「雷」エネルギーカードを自分の場の「雷」ポケモンに好きなように。H = 0・つける先がない・山札 0 枚は 1 回切る） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・P320・P309・v0.38・v0.75 | 同 `AttractCurrentTest` |
| ゆうでんの足りない山札（FC1）・レインボーエネルギー（RB2）・つける先の色の読み方（VS1・CE1・CE2・CM1）・うらのカード（FD1） | 裁定が未解決（既存の問いで止める。FC1 は足りない「おもて」の数がありうる山札で宣言の前に止まる。エンジンの制限） | v0.44・v0.58・v0.67・v0.88 | 同 `AttractCurrentTest` |
| ギガボルト（1 枚の共有のコイン。「おもて」で 60、「うら」で 40 とマヒ） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.35 | 同 `GigavoltTest` |
| なかまをよぶ（山札のヤミカラスを 1 枚ベンチに。山札にないのは処理の対象がない。ベンチに空きがなければワザの失敗） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.309・p.323 | 同 `CallForFamilyTest` |
| むれでつつく（自分のベンチの「ヤミカラス」の数のコイン → 10 + 10H。N = 0 なら 10） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.39〜v0.49 | 同 `CoinSourceTest`・`AuditTest` |
| ダークフレイム（炎のトラッシュ → 20 → トラッシュの「悪」エネルギーカードを 1 枚つける。悪エネルギー（特殊エネルギーカード）を場の外でも「悪」エネルギーカードとあつかう。なければ省く） | 実装済み・テスト済み・対戦で確かめた（順番と悪エネルギーの扱いは実装上の読み方） | 印刷の文面・P320・P309・p.323・RUL-ENERGY-DISCARD-ATTACKS（範囲） | 同 `DarkFlameTest` |
| くろいキバ（「悪」エネルギーの個数のコイン → 30 + 10H。レインボーは数えない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.112 | 同 `BlackFangTest` |
| ファイヤーラッシュ（自分の場全体の「炎」エネルギーカードを好きなだけトラッシュ → 実際の枚数のコイン → 40H。選べるのに 0 枚は HC5） | 実装済み・テスト済み・対戦で確かめた（0 枚は裁定が未解決） | 印刷の文面・v0.82・v0.31 | 同 `RushingFlamesTest` |
| だいぎゃくてん？（お互いの場のポケモンの数のコインを 1 組 → 相手に 10H、その後、自分に 10T） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.35・p.321 | 同 `MiraculousComebackTest` |
| ESPのやり直しのあとの要素が読むトラッシュ・ダメージの結果を運ぶ（既存のほうでん・くもがくれガスなどの内部エラーを直した）・ESPの実在する経路（［サイコリンク］と色マーカー。v0.112 の説明を訂正） | 実装済み・テスト済み（直接作った盤面。正式な対戦の使用実績ではない） | v0.66 | 同 `EspRealPathTest` |
| ESPのやり直しのあとの、入れ替えの結果（からめとるなど） | エンジンの不具合（見つけたが直していない。黙ってマヒを省く） | — | — |
| ログの監査（文面から読んだ数・色・名前・係数と、ログから組み立てた場・コイン・カードの動き・ダメージで照らす） | 実装済み・テスト済み・対戦で確かめた | 7 章 | tests/log_audit.py の `v113_problems`・同 `AuditTest`・`--batch v0.113` |
| 未対応の数（全対象 127・neo 57・拡張パック以外 70） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 6 枚の外部照合（pcg-search.com・カードの画像）・PR1-078 のレベル | 原典未確認（kyuura への報告事項） | していない | — |

## v0.112: 水エネルギーの個数によるコインとドローの 2 枚

[energy-coins-draw-v0.112.md](energy-coins-draw-v0.112.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 2 枚・ワザ 4 の登録（写しの組 pool_v0_112。印刷の文面のまま。しょくしゅをつかうは新しい型で 2 枚が型・登録の値を共有（同じデータの組にはしない）、どくばりは既存の `PoisonOnHeads`、ふしょくえきは新しい型。PR1-051 のデータの欠けは補わない） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_energy_coins_draw_v0_112.py `RegistrationTest` |
| しょくしゅをつかう（実際に使ったポケモンの「水」エネルギーの個数だけワザの説明のコイン → 確定した「おもて」の数 × 2 枚を 1 回で引く。山札が足りなければ引けるだけ・効果で引くので負けにしない。0 個なら投げない。自分への効果なので相手の状態で止めない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・p.311・p.312・v0.37・v0.89 | 同 `TentacleGripTest` |
| しょくしゅをつかうの数える「水」の個数が読み方で変わる場面（TE1・RB1・BZ2・MEC1・CE1・CE2。［おいしげる］は問わない） | 裁定が未解決（既存の問いで止める。新しい停止コードはない） | v0.49〜v0.89 | 同 `test_color_questions_and_wild_growth` |
| ESPのやり直し（同じ枚数を投げ直し、確定した結果で 1 回引く）・再開・先読み（「おもて」の数でまとめる・3 つの方法で同じ）・引いたカードの非公開 | 実装済み・テスト済み（ESPは仕組みの確かめ） | v0.66・v0.35・p.312 | 同 `TentacleGripTest` |
| どくばり（20 のあと「おもて」で通常のどく。英語の欄のマヒは採らない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.3a | 同 `PoisonStingTest` |
| ふしょくえき（40 のあと 1 枚の共有のコイン。「おもて」で相手をマヒ、「うら」で次の自分の番にこのワザだけを使えない。相手へのマヒが無効でも投げる。ESPは同じ結果を両方が使う） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.35・v0.76・v0.34 | 同 `CorrosiveAcidTest` |
| ふしょくえきを相手のワザとして使う | エンジンの未対応（既存の `UNSUPPORTED_COPIED_ATTACK`。ルールの禁止ではない） | v0.35 | 同 `test_copying_the_lock_stays_unsupported` |
| ログの監査（文面から読んだ色・数・面と、ログから組み立てたエネルギー・コイン・引いたカード・手札で照らす） | 実装済み・テスト済み・対戦で確かめた | 6 章 | tests/log_audit.py の `v112_problems`・同 `AuditTest`・`--batch v0.112` |
| 未対応の数（全対象 133・neo 62・拡張パック以外 71） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 2 枚の外部照合（pcg-search.com・カードの画像）・SI-016 のどくばりの日英の違いの原典での確定 | 原典未確認（kyuura の既存の記録を報告の対象にした） | していない | — |

## v0.111: 場のエネルギーカードの枚数とワザの使用条件の 4 枚

[field-energy-card-counts-v0.111.md](field-energy-card-counts-v0.111.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 4 枚・ワザ 8 の登録（写しの組 pool_v0_111。印刷の文面のまま。ちょうねんりき・はたくは `DAMAGE_ONLY`、新しい型 2 で 2 つのワザ。同じデータの 2 組 SC-ES1-022・SC-PR1-060 は id ごとに登録し、登録の値を共有。データの欠けは補わない） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_field_energy_card_counts_v0_111.py `RegistrationTest` |
| サイコクラッシュ（ワザを実際に使ったプレイヤーの相手の場（バトル場と控え）の「超」の基本エネルギーカードの枚数 × 10 が基本となるダメージ。目安を加えない。0 枚なら 0。弱点・抵抗力はそのあと。控えの防護では除かない。自分の場・個数は数えない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・GR-2000-P321-ATTACK-DAMAGE・v0.50 の数え方 | 同 `PsychoCrushTest` |
| サイコクラッシュの数えるカードの色が決まらない場面（TE1・RB1・BZ2・MEC1・CE3。ポケモンごと。［おいしげる］は問わない。ダメージの要素が無効なら問わない） | 裁定が未解決（既存の問いで止める。新しい停止コードはない） | v0.49〜v0.88 | 同 `test_color_questions_stop_per_pokemon`・`test_void_damage_does_not_ask` |
| シンクロウェーブ（実際に使うポケモンと相手の対戦ポケモンのエネルギーカードの枚数が同じときだけ使える。宣言の確かめ `ENERGY_CARD_COUNTS_DIFFER`。必要なエネルギーの確認のあと・こんらんのコインの前。拒否で状態・乱数・ログを変えない。色・個数を問わない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.50 の数え方 | 同 `SynchroWaveTest` |
| 宣言のあとの変わり身の術の入れ替えで比べ直さない | 実装上の読み方 | v0.65 の変わり身の術 | 同 `test_ninja_trick_switch_after_declaration_is_not_rechecked` |
| 相手のワザとして使うとき（サイコクラッシュは実際に使ったポケモンの相手の場。シンクロウェーブはピクシー・ピッピは選べない、カスミのコダックは HC9）・うらのカード（FD1 で止めない）・先読み（3 つの方法で同じ。legacy に切りかえない）・決定の再開・保存（形式 26 のまま） | 実装済み・テスト済み | v0.31／v0.40・v0.67 | 同 `CopyAndStateTest` |
| v0.83 のやさしいモルフォンの使ってから失敗するシンクロウェーブ | 変えていない | v0.83 | 同 `test_old_gentle_venomoth_still_fails_after_use` |
| ログの監査（文面から読んだ色・数・条件と、ログから組み立てた場のカードで照らす）と、正式な対戦で見つけた監査の既存の不足 2 つ（［きせきのかぜ］の場の「にげる」の個数・テクスチャーマジックの抵抗力）の修正 | 実装済み・テスト済み・対戦で確かめた | 6 章 | tests/log_audit.py の `v111_problems`・同 `AuditTest`・`--batch v0.111` |
| 未対応の数（全対象 135・neo 62・拡張パック以外 73） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 4 枚の外部照合（pcg-search.com・カードの画像）・ガイドブックの既存の転記のシンクロウェーブの書き方 | 原典未確認（転記は根拠にしていない。kyuura への報告事項） | していない | — |

## v0.110: こらえる・こうてつかと、期間つきのきぜつ回避の 2 枚

[endure-armor-up-v0.110.md](endure-armor-up-v0.110.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 2 枚・ワザ 4 の登録（写しの組 pool_v0_110。印刷の文面のまま。たいあたりは `DAMAGE_ONLY`、だいばくはつは既存の `DamageAndSelfDamage(60)`（文面と反動の数はテストで照らす）、新しい型 1 で 2 つのワザ） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_endure_armor_up_v0_110.py `RegistrationTest` |
| 使うときのコイン（ワザの説明のコイン 1 枚。「おもて」で自分に与える。「うら」は失敗にしない・前の効果を消さない。こんらんのコインと別。ESPのやり直しは確定した結果で） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面（日本語）・v0.66 のESPの範囲 | 同 `UseTest` |
| こらえる（次の相手の番・相手のワザのダメージ）・こうてつか（与えた番〜次の自分の番の終わり・ワザのダメージ。だいばくはつの反動・返す効果を含む）。ダメージは受けたまま、きぜつの判定で今有効な最大HP − 10 にする。1 回で消えない。ベンチ・進化・期限で消える。特殊状態・ガスで止まらない | 実装済み・テスト済み・対戦で確かめた | GR-2000-P321-ATTACK-DAMAGE・GR-2000-P323-KNOCKOUT・CR-GUTS-REMAINING-HP（数え方）・GR-2000-P322-PERSISTENT-EFFECTS | 同 `SurvivalTest`・`CopyAndStateTest` |
| どく・ダメージカウンター・特殊能力のダメージ・直接のきぜつには当たらない（前から HP 以上のポケモンを復活させない） | 実装済み・テスト済み | GR-2000-P320-COUNTER-MOVE・GR-2000-P321-ATTACK-DAMAGE | 同 `SurvivalTest` |
| 残りHPを 10 にする時点（残りHPがなくなったすぐあとか、きぜつの判定か）で結果が変わる場面（KS1）・きぜつの判定の効果（こんじょう・きあいのハチマキ・学習装置・［ファイナルビーム］・みちづれ）との重なり（KS2） | 裁定が未解決（止める。KS1・KS2 は新規） | — | 同 `TimingAndOverlapTest` |
| こうてつかのこんらんの 20 で残りHPがなくなる場面 | 裁定が未解決（既存の `UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`） | v0.3c | 同 `test_confusion_20_with_armor_up` |
| スピードスターのダメージでも生き残る | 実装上の読み方（v0.60 の読み方の当てはめ） | v0.60 5 章 | 同 `test_speed_star_and_unbounded_coins` |
| 先読み（使うときのコインの両面・実際の乱数を使わない・legacy に落とさない・上限なしコインの組）・保存と複製（形式 26 のまま）・不変条件・決定の再開 | 実装済み・テスト済み | 7 章・8 章 | 同 `TimingAndOverlapTest`・`CopyAndStateTest` |
| ログの監査（文面から読んだ期間・範囲・残りHPと、ログから組み立てた効果・ダメージ・最大HPで照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v110_problems`・同 `AuditTest`・`--batch v0.110` |
| 未対応の数（全対象 139・neo 62・拡張パック以外 77） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 2 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.109: 期限つきの被ダメージ時のコインとサイコパニックの 3 枚

[timed-damage-guards-v0.109.md](timed-damage-guards-v0.109.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 3 枚・ワザ 6 の登録（写しの組 pool_v0_109。印刷の文面のまま正規化しない。説明文のない 2 つは `DAMAGE_ONLY`、新しい型 3 で 4 つのワザ） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_timed_damage_guards_v0_109.py `RegistrationTest` |
| ぬるぬる・かわす・ブリンク（使ったポケモン自身に次の相手の番だけ。使ったときに投げない。受けるときの最終ダメージが 0 より大きいときだけ投げる。面・投げる人・範囲は文面ごと。ダメージだけ防ぐ。どく・ダメージで消えない。ベンチ・進化・きぜつ・期限で消える） | 実装済み・テスト済み・対戦で確かめた | v0.60 のかげぶんしん・v0.83 のリフレクトシールドの位置と T21・GR-2000-P322-PERSISTENT-EFFECTS | 同 `GuardTest`・`CopyTest` |
| ブリンクの投げる人（書かれていない） | 実装上の扱い（v0.2d の記録上の規約で持ち主。結果は変わらない） | v0.2d のコインの規定 2 章の 4（SUPPORTED）・v0.66 のESPの範囲 | 同 `GuardTest`・`DecisionAndPreflightTest` |
| 「相手のワザ」と「ワザ」の範囲（発生元 `Incoming` で決める。ブリンクを狭めない） | 実装済み・テスト済み（違いの出る場面は今の写しでは起こらない） | v0.103 | 同 `test_scope_follows_the_actual_user` |
| 計算の途中の決定（お上品攻撃）・v0.108 の +20 のあとの最終ダメージで投げる・先読みは両面を試す・上限なしコイン・ESPのやり直しの対象外・保存と複製・不変条件 | 実装済み・テスト済み | 4 章・7 章 | 同 `DecisionAndPreflightTest` |
| 重なり（リフレクトシールドとは RF1、かげぶんしん・「とうめい」・2 つの期限つきの効果とは GO1。どのコインの前にも止める） | 裁定が未解決（止める。GO1 は新規） | — | 同 `OverlapTest` |
| サイコパニック（今のタイプが超なら 1 段階を 60。弱点・抵抗力はそのあと。今の姿・色の読み方・コピーの実際の受け手） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.45 の型の問い合わせ（VS1） | 同 `PsychicPanicTest` |
| ログの監査（文面から読んだ面・投げる人・範囲と、ログから組み立てた効果・色で照らす）と、v0.108 の監査の誤検出の修正 | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v109_problems`・同 `AuditTest`・`--batch v0.109` |
| 未対応の数（全対象 141・neo 64・拡張パック以外 77） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 3 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.108: 持続するダメージの変更・特殊状態を参照する 5 枚

[damage-modifiers-condition-bonuses-v0.108.md](damage-modifiers-condition-bonuses-v0.108.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 5 枚・ワザ 10 の登録（写しの組 pool_v0_108。印刷の文面のまま正規化しない。既存の型 4・(ねむり, こんらん) の組に結び付けた書き方を加えた 1・新しい型 5 で 5 つのワザ） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_damage_modifiers_condition_bonuses_v0_108.py `RegistrationTest` |
| マイナスイオン・あまえる（次の相手の番、受けた相手が使うワザによるダメージを 2 段階で -10。受けるのがだれでも（控え・自分へのダメージも）。弱点の前。0 以下なら復活させない。発生源がはなれても消えない） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P321-DAMAGE-ORDER・GR-2000-P321-ATTACK-DAMAGE・GR-2000-P322-PERSISTENT-EFFECTS | 同 `DealtReductionTest` |
| なきつく・なきごえの範囲（「このカード」へのダメージだけ・NK5）は変えない。新しい効果は旧問い合わせに拾われない（二重に減らさない） | 実装済み・テスト済み | v0.34・v0.76 | 同 `DealtReductionTest`・test_persistent_attack_modifiers_v0_76 |
| かみくだく（30 のあと、次の相手の番と次の自分の番に受けるワザのダメージの 8 段階 +20。最初の 30 には加えない。HP 以上・効果を受けない相手には与えない） | 実装済み・テスト済み・対戦で確かめた | v0.92 のいやなおと（同じ全文）・GR-2000-P321-DAMAGE-ORDER | 同 `CrunchTest` |
| もうどく（ダメージの前に相手がどくなら 30 + 10、そのあと通常のどく。特殊などくは通常のどくに） | 実装済み・テスト済み・対戦で確かめた（宣言の前からどくの 40 は単体テストだけ） | p.322・印刷の文面 | 同 `ToxicTest` |
| たたきおこす（ねむり・こんらんなら 20 + 20、そのあとその 2 つだけを回復させる相手への効果。回復で特殊能力が再びはたらく） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.72 のめざめのキッス・v0.8 の G13 | 同 `SlapAwakeTest` |
| わるいうた・プラスイオン・とげたまタックル・まきつく・かえんほうしゃ（既存の型。形だけの確かめの型は全文で照らした） | 実装済み・テスト済み・対戦で確かめた | 既存の型・RUL-ENERGY-DISCARD-ATTACKS | 同 `ReusedTypeTest` |
| 発生元（ミュウの［ニュートラルシールド］は実際の使い手の今の姿）・コピー・決定の再開（お上品攻撃・［ぶんれつ］・［にげこむ］・8 段階の順番）・不正な答えの拒否・先読みの 3 つの方法・保存 | 実装済み・テスト済み | v0.103・v0.66・v0.65・v0.87・v0.35・7 章 | 同 `DecisionAndRecordTest` ほか |
| こんらんの 20（UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS）・NK5・SS1・KG1・G37・HC3・T19b・HC9（既存の未解決。新しい問いはない） | 裁定が未解決（止める） | — | 同 各テスト |
| オウムがえしで受けた -10 を返す（UNSUPPORTED_MIRROR_MOVE_EFFECT） | エンジンの未対応（既存。止める） | — | 同 `test_mirror_move_cannot_return_it` |
| ログの監査（-10 の 2 段階・状態で決まる基本となるダメージ・どく・回復・与えた効果の期間と数をログから照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v108_problems`・同 `AuditTest`・`--batch v0.108` |
| 未対応の数（全対象 144・neo 66・拡張パック以外 78） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 5 枚の外部照合（pcg-search.com・カードの画像）・英語の欄との違い（マイナスイオンの英語の範囲・消える契機） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.107: コインによる成否・特殊状態・防護の 9 枚

[coin-failure-status-flight-v0.107.md](coin-failure-status-flight-v0.107.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 9 枚・ワザ 16 の登録（写しの組 pool_v0_107。印刷の文面のまま正規化しない。既存の型 6・値と組に結び付けた書き方を加えた 3・新しい型 4 で 7 つのワザ。SC-PR1-018 の 2 枚はでんきショックの登録だけを共有） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_coin_failure_status_flight_v0_107.py `RegistrationTest` |
| とげでつつく・ヘッドプレス・からではさむ（失敗のコイン 1 枚 →「おもて」なら 20 → どく／マヒ。「うら」ならワザ全体の失敗。ダメージだけの防護には投げ、ワザをうけない相手は HC3） | 実装済み・テスト済み・対戦で確かめた | p.323 の失敗・CR-STICKY-VS-PREVENTED・CR-EFFECTS-AFTER-KO | 同 `FailureStatusTest` |
| とつぜんじばく（失敗のコイン →「おもて」ならじばくと同じダメージのまとまり。自分への 40 はワザによるダメージ、控えへの 10 は弱点・抵抗力なし。相手だけが無効でも投げる） | 実装済み・テスト済み・対戦で確かめた（［だつりょくえき］・お上品攻撃の決定は単体テストだけ） | v0.39 のじばく・GR-2000-P321-ATTACK-DAMAGE・CR-GAMBLE-VS-PREVENTED | 同 `SuddenExplosionTest` |
| そらをとぶ（4 つの書き方。1 枚のコインの「おもて」で 30 と次の相手の番のワザのダメージと効果を受けない防護、「うら」でワザ全体の失敗。防護はダメージ・反応のあとに実際の使い手へ） | 実装済み・テスト済み・対戦で確かめた | p.323 の失敗・v0.31 のバリアー・GR-2000-P322-PERSISTENT-EFFECTS | 同 `FlyTest` |
| へんずつう（20 はコインの両面で与え、コインでこんらんの対象だけが決まる。相手・自分の片方だけに対象が残っても投げる） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P309-ATTACK-PROCEDURE・GR-2000-P321-PREVENTED-ELEMENTS | 同 `MigraineTest` |
| レインボーパウダー（20 のあとの 1 枚で「おもて」マヒ・「うら」どく） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.41 の型 | 同 `RainbowPowderTest` |
| ダブルラリアット・みずかけ・たいあたり・でんきショック・でんげき（既存の型。形だけの確かめの型は全文で照らした） | 実装済み・テスト済み・対戦で確かめた | 既存の型 | 同 `ReusedTypeTest` |
| 発生元（進化したリングマ・バタフリーのワザはミュウに無効）・コピー（使ったポケモンに防護・反動・こんらん）・ESP・決定の保存と再開・不正な答えの拒否・先読みの 3 つの方法 | 実装済み・テスト済み（ESP の正規の投げ直しは持ち主の確かめを外した試験の中だけ） | v0.103・v0.31・v0.66・6 章 | 同 `DecisionTest` ほか |
| v0.4b・HC3・T19b・C18・DR8・ES3・G37（既存の未解決。新しい問いはない） | 裁定が未解決（止める） | — | 同 各テスト |
| ログの監査（失敗のコインと残る要素・ダメージの要素の並び・特殊状態と防護の対象・コインの面と特殊状態をログから照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v107_problems`・同 `AuditTest`・`--batch v0.107` |
| 未対応の数（全対象 149・neo 70・拡張パック以外 79） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 9 枚の外部照合（pcg-search.com・カードの画像）・英語の欄との違い（とつぜんじばくの英語の 2 回の「Flip a coin.」） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.106: 数とコインを組み合わせる 11 枚

[counts-coins-compositions-v0.106.md](counts-coins-compositions-v0.106.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 11 枚・ワザ 21 の登録（写しの組 pool_v0_106。同じデータの 2 組は登録の値を共有し、id・記録は別。印刷の文面のまま正規化しない。既存の型 10・名前・しきい値・範囲と名前の組と結び付けた書き方を加えた 5・新しい型 5） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_counts_coins_compositions_v0_106.py `RegistrationTest` |
| いかりのとっしん（目安 + 相手へのダメージの時点のカウンター × 10 → 自分にも 20。反動は相手が受けなくても受ける） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P321-DAMAGE-ORDER・GR-2000-P321-ATTACK-DAMAGE | 同 `RagingChargeTest` |
| れんぞくぎり（4 枚の「おもて」の数の表 0・10・20・40・80 を目安 10 へ追加。0 枚でも失敗ではない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.35 の「おもて」の数でまとめる先読み | 同 `FuryCutterTest` |
| ハイドロカッター（エネルギーカードの枚数ぶん・3 枚までのコイン →「おもて」× 40。無色2個エネルギーは 1 枚。0 枚なら投げない） | 実装済み・テスト済み・対戦で確かめた | 印刷の文面・v0.50 の枚数の数え方 | 同 `HydrocutterTest` |
| おんねん（目安 + 相手が取ったサイドの数 × 10。準備で置く数 − 今の枚数。きぜつ・トレーナーで取ったもの） | 実装済み・テスト済み・対戦で確かめた（トレーナーで取った場面は単体テストだけ） | GR-2000-P323-KNOCKOUT・コードのサイドの枚数を変える所 | 同 `GrudgeTest` |
| ローリングニードル（3 枚 1 組の同じ「おもて」の数で、相手に 40 + 10h・自分に 10h。相手が無効でも投げ、自分へのダメージは受ける。先読み・候補も同じ組） | 実装済み・テスト済み・対戦で確かめた | v0.34 の `void_coin_question`・v0.35 | 同 `RollingNeedleTest` |
| みんなでスパーク・なかまのちから（今の姿の名前の完全一致。お互いの場／自分のベンチ。うらのカードは FD1） | 実装済み・テスト済み・対戦で確かめた | GR-2000-P312-FIELD・v0.39・v0.49・v0.67 | 同 `CountTest` |
| かたくなる（20 以下は 0。8 段階の順番の決定）・ネギでつく（このワザだけの禁止。ベンチで消える）・すながくれ・でんきショック・ぶきみなひかり・みだれひっかき | 実装済み・テスト済み・対戦で確かめた（8 段階の順番の決定は単体テストだけ） | GR-2000-P321-DAMAGE-ORDER・GR-2000-P322-PERSISTENT-EFFECTS | 同 `HardenTest`・`LeekSlapTest`・`ReusedTypeTest` |
| 発生元（進化したポケモンのワザはミュウに無効）・コピー（使ったポケモンとその持ち主で数える）・へんしん（今の姿の名前） | 実装済み・テスト済み | v0.103・v0.31・v0.49 | 同 各テスト |
| 決定の保存と再開・不正な答えとコマンドの拒否・先読みの 3 つの方法 | 実装済み・テスト済み | 5〜7 章 | 同 `DecisionTest`・`RollingNeedleTest`・`FuryCutterTest` |
| v0.4b・HC3・C18・FD1・ES3（既存の未解決。新しい問いはない） | 裁定が未解決（止める） | — | 同 各テスト |
| ログの監査（コインの枚数と共有・相手と自分への基本となるダメージと順番・数えたポケモン・取ったサイド・エネルギーカードの枚数をログから照らす） | 実装済み・テスト済み・対戦で確かめた | 8 章 | tests/log_audit.py の `v106_problems`・同 `AuditTest`・`--batch v0.106` |
| 未対応の数（全対象 158・neo 74・拡張パック以外 84） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 11 枚の外部照合（pcg-search.com・カードの画像）・英語の欄との違い（ネギでつくのベンチの注記） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.105: 回復・山札からの進化・コインの分岐の 5 枚

[recovery-evolution-coin-branches-v0.105.md](recovery-evolution-coin-branches-v0.105.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 5 枚・ワザ 8 の登録（写しの組 pool_v0_105。印刷の文面のまま正規化しない。既存の型 3（ころがる・ミラクルりんぷんは説明の並び・かたくなるはしきい値と結び付いた書き方を明示して追加）・新しい型 4） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_recovery_evolution_coin_branches_v0_105.py `RegistrationTest` |
| かたくなる（8 段階で 20 以下は 0、30 以上はそのまま。ダメージ以外の効果は受ける） | 実装済み・テスト済み | GR-2000-P321-DAMAGE-ORDER・v0.45 の `ZERO_IF_BELOW`・写しの値は 10 の倍数 | 同 `HardenTest`・`RegistrationTest.test_damage_values_are_counter_units` |
| 回復のあとの山札からの進化（`EvolveAttackerFromDeck` の `gate`・`required`・`shuffle_if_looked`。1 枚のコインで回復と進化。選べるカードがあれば必ず 1 枚・山札を見た場合だけ 1 回切る・選べるもののない決定（A3）・通常の進化の制限・回復のあとの場で確かめる） | 実装済み・テスト済み | 印刷の文面・GR-2000-P309-EVOLUTION-BY-NAME・GR-2000-P310-EVOLUTION・GR-2000-P312-DECK-HAND-DISCARD・v0.82・v0.84 | 同 `EvolveFromDeckTest` |
| 見えない山札の中身（宣言の受け付け・相手の観測・決定の有無が、選べるカードの有無で変わらない。DV2・GV1・［れんさしんか］の PW4 は山札を見る前に公開の情報で止める） | 実装済み・テスト済み | v0.84 の A3・`HIDDEN_COUNT_KINDS` | 同 `EvolveFromDeckTest.test_hidden_deck_contents_do_not_leak`・`test_public_questions_do_not_depend_on_the_deck` |
| ハイパーリバース・サイコリーフ（相手のエネルギーの個数 `DefenderEnergyUnitsTimes`・`Coin(per_opponent_energy)`。与えたダメージ（最終ダメージ）ぶんの回復 `Drain(full, reach)`。0 個・与えなかったら回復なし。ダメージを受けない相手へのコインは v0.4b の問いのまま） | 実装済み・テスト済み | GR-2000-P319-HP-AND-DAMAGE・GR-2000-P320-RECOVERY・v0.83 の個数 | 同 `DrainTest` |
| プレゼント（3 枚 1 組のコインの「おもて」の数で 1 つの分岐だけ。相手の対戦ポケモンへのダメージか、相手の対戦ポケモンからとりのぞく `HEAL_OPPONENT_ACTIVE`。ダメージだけを防ぐ状態は回復を止めない・バリアーは HC3・「とうめい」は 1 回・ESP は 3 枚を一度に） | 実装済み・テスト済み | GR-2000-P321-PREVENTED-ELEMENTS・v0.34 の `void_coin_question` | 同 `PresentTest` |
| 発生元（進化したバタフリーのワザはミュウに無効、たねのセレビィ・デリバードは受ける）・コピー（使ったポケモンに名前の条件で重ねられない）・へんしん（進化を禁じる） | 実装済み・テスト済み | v0.103・p.309・v0.49 | 同 `DrainTest`・`PresentTest`・`EvolveFromDeckTest` |
| 決定の保存と再開・不正な答えの拒否・先読みの 3 つの方法 | 実装済み・テスト済み | 8 章 | 同 `DecisionTest`・`EvolveFromDeckTest.test_the_required_choice_rejects_a_decline` |
| DV2・GV1・PW4・H1・HC3・v0.4b・GK1・T19b・ES3・G37（既存の未解決。新しい能力で解決しない。プレゼントの G37 と、山札の中身によらない DV2・GV1・PW4 は止めすぎ） | 裁定が未解決（止める） | — | 同 `EvolveFromDeckTest`・`PresentTest` |
| ログの監査（コイン・分岐・ダメージと回復の数・山札から重ねた進化カード・切る回数をログから、山札を見た場合だけ切ることをやり直しの山札の枚数から照らす）・既存の監査の欠け（やさしいキマワリのひざしをかえす）の直し | 実装済み・テスト済み・対戦で確かめた | 9 章 | tests/log_audit.py の `v105_problems`・tools/existing_effect_games.py の `v105_replay_problems`・同 `AuditTest`・`--batch v0.105` |
| 未対応の数（全対象 169・neo 78・拡張パック以外 91） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 5 枚の外部照合（pcg-search.com・カードの画像）・英語の欄との違い（からやぶりしんか・ひざしをあびるの切る条件） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.104: 回復のワザを持つポケモン 12 枚と、回復の量・対象・とりのぞくかの選択

[healing-pokemon-v0.104.md](healing-pokemon-v0.104.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 12 枚・ワザ 24 の登録（写しの組 pool_v0_104。印刷の文面のまま正規化しない。同じデータの 3 組は id ごとに登録し同じ値にまとめる。句点の違う IP1-018 は id の登録で処理の値を同じに。既存の型 11（形だけの検査の型は原文と処理を照らした）・フシギダネのかいふくの書き方 `HEAL_ONE_IF_DAMAGED_TEXTS`・新しい型 7） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_healing_pokemon_v0_104.py `RegistrationTest` |
| 回復の量・対象（`HealCounters` の `every`・`per_heads`・`HEAL_BOTH_ACTIVE`、`TargetHeal` の `every`・`side`。のっている数まで。0 個は効果を受けず続く要素は処理する。ダメージではない） | 実装済み・テスト済み | GR-2000-P320-RECOVERY・GR-2000-P309-ATTACK-PROCEDURE | 同 `HealAmountTest`・`ReachTest.test_heals_are_not_damage` |
| あまいみつ（コイン → 自分の場から選ぶ → すべて）・ミルクのみ（コイン 2 枚 →「おもて」×2）・おひるね・ねむる（すべて →（どく・ねむり・マヒ・こんらんの回復）→ 自分をねむり）・やさしいうた（自分 → 相手の対戦ポケモンから 2 個ずつ → 相手をねむり）・フラワーダンス（自分の場の今の姿の名前「キレイハナ」×30）・もうとっしん（80 → 自分に 30 → このワザだけの禁止） | 実装済み・テスト済み | 印刷の文面・v0.41・v0.89・v0.90・v0.40 の要素 | 同 `HealAmountTest`・`ConditionOrderTest`・`FlowerDanceTest`・`HighSpeedChargeTest` |
| 取り除くかを選ぶ回復（プリンのかいふく。`OptionalHealSelf`・決定 `OPTIONAL_HEAL`・ログ `attack_heal_declined`。のっていなければ決定を出さない。「ダメージを与えたら」の条件はない） | 実装済み・テスト済み | 実装上の読み方（「ことができる」） | 同 `HealAmountTest.test_first_aid_is_optional_and_needs_counters`・`DecisionTest` |
| 受ける判定（「とうめい」は同じワザで 1 匹 1 回・バリアー・［ニュートラルシールド］は v0.103 の発生元で判定・「ダメージを受けない」状態は止めない。相手が受けなくても自分の回復は残る） | 実装済み・テスト済み | GR-2000-P321-PREVENTED-ELEMENTS・v0.9 の T4・T8・v0.103 | 同 `ReachTest` |
| 決定の保存と再開・不正な答えの拒否・先読みの 3 つの方法 | 実装済み・テスト済み | 6 章 | 同 `DecisionTest` |
| T27・HC3・MM1・MM2・FD1・両方の対戦ポケモンのねむりのポケモンチェック・相手のワザとして使うもうとっしん（既存の未解決・未対応。新しい能力で解決しない） | 裁定が未解決・エンジンの未対応（止める） | — | 同 `ReachTest`・`HighSpeedChargeTest` |
| ログの監査（エンジンの回復の要素を読まずに、宣言の時点のダメージ・特殊状態とこのワザのコインから、対象・数・取り除くかの決定・特殊状態の回復・ねむり・フラワーダンスの数を照らす） | 実装済み・テスト済み・対戦で確かめた | 10 章 | tests/log_audit.py の `v104_problems`・同 `AuditTest`・`tools/existing_effect_games.py --batch v0.104` |
| 未対応の数（全対象 174・neo 82・拡張パック以外 92） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 12 枚の外部照合（pcg-search.com・カードの画像）・英語の欄との違い（フラワーダンス・プリンのかいふく） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.103: ミュウの 2 枚と、無効にする効果の判定に渡す発生元

[neutral-shield-attack-origin-v0.103.md](neutral-shield-attack-origin-v0.103.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 2 枚の登録（写しの組 pool_v0_103。印刷の文面のまま正規化しない。同じデータの 1 組は id ごとに登録し同じ値にまとめる。ねんりき=ParalyzeOnHeads（原文と処理を照らした）） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_neutral_shield_attack_origin_v0_103.py `RegistrationTest` |
| ［ニュートラルシールド］（常にはたらく。場のどこでも。ねむり・マヒ・こんらんではたらかない。持つ個体自身だけ。相手（実際の使い手）の進化ポケモン（実際にワザを使う・返す個体の今の姿）からのワザの分類のダメージと効果の要素を無効にする。特殊能力・こんらん・どく・トレーナー・自分のワザ・支払いは範囲の外） | 実装済み・テスト済み | 印刷の文面・v0.10 の「カイリキーが」「つかえない」・v0.49 の今の姿・v0.31 のバリアーの窓 | 同 `ScopeTest`・`BorrowedAndFormTest`・`OriginClassTest` |
| 無効にする効果の判定に渡す発生元（`events.Incoming`。`first_void` の必須の引数。実際の処理・コインの役割・先読み・返す効果の予測・JS1・FA1・SS1・BG1・CX1・MG2・DW2・受けた記録・上限なしのコイン・legacy が同じ発生元。子の枠を開く前の判定も、これから起こす処理の発生元） | 実装済み・テスト済み | GR-2000-P321-ATTACK-DAMAGE・`events.FRAME_DAMAGE_CLASS` | 同 `OriginClassTest`・`CoinTest`・`SharedQueryTest` |
| ワザの途中で場をはなれた発生元（要素を始めたときの今の姿を記録して使う。決定をまたいで要る経路は `UNSUPPORTED_ATTACK_SOURCE_LEFT_PLAY`） | 実装済み・テスト済み（決定をまたぐ経路は今の写しにない） | エリカのハクリューのつれさる | 同 `DecisionAndCopyTest`・`BorrowedAndFormTest` |
| HC3・v0.4b・TF1・MG2・DW2・SS1・FA1・W24（既存の未解決。新しい能力で解決しない） | 裁定が未解決（止める） | — | 同 `CoinTest`・`BorrowedAndFormTest` |
| トレーナーの使用中に対戦が終わる（v0.102 までの内部エラー。使用中のカードをトラッシュしてから終える） | 実装済み・テスト済み | 見つけた既存の不具合（9 章） | 同 `GameEndDuringTrainerTest` |
| ログの監査（エンジンの判定を読まずに、発生元・今の姿・受け手・分類・無効を照らす） | 実装済み・テスト済み・対戦で確かめた | 6 章 | tests/log_audit.py・同 `AuditTest`・`tools/existing_effect_games.py --batch v0.103` |
| 未対応の数（全対象 186・neo 86・拡張パック以外 100） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 2 枚の外部照合（pcg-search.com・カードの画像）・ねんりきの日英の違い（日本語「マヒ」・英語「Confused」） | 原典未確認 | していない（日本語を採用。kyuura への報告事項） | — |

## v0.102: トランセル・バリヤードの 4 枚と、弱点・抵抗力の影響を受けない特殊能力の共通の問い合わせ

[weakness-resistance-powers-v0.102.md](weakness-resistance-powers-v0.102.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 4 枚の登録（写しの組 pool_v0_102。印刷の文面のまま正規化しない。同じデータの 2 組は id ごとに登録し同じ値にまとめる。ふしぎなこな=ConfuseOnHeads・ジャグリング=CoinFlipDamage(4, 10)。キャタピーから進化） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_weakness_resistance_powers_v0_102.py `RegistrationTest` |
| ［グリーンシールド］（常にはたらく。場のどこでも。発生源のねむり・マヒ・こんらんで消える。持ち主の場の今のタイプが「草」のポケモン（自身も）の弱点だけを当てはめない。抵抗力は当てはめる） | 実装済み・テスト済み | 印刷の文面・v0.46 の常にはたらく特殊能力 | 同 `GreenShieldTest` |
| ［ニュートラルダメージ］（常にはたらく。ベンチにいるときだけ。特殊状態の条件なし。お互いのバトル場のポケモンの弱点・抵抗力を当てはめない。控えには当てはまらない） | 実装済み・テスト済み | 印刷の文面・v0.46 の常にはたらく特殊能力 | 同 `NeutralDamageTest` |
| 弱点・抵抗力を当てはめるかの共通の問い合わせ（`weakness_resistance_ignored`・`Receiving`。`calculate_with_stadium` の必須の引数。先読み・返す効果・こんらん・JS1・Z9・上限なしのコイン・決定の不変条件が同じ答え。性質は変えない。除く範囲を運ぶ） | 実装済み・テスト済み | p.321・p.322・v0.57 のスタジアムの 3・4 段階の算術 | 同 `CalculationTest`・`OtherPathsTest` |
| Z9・JS1・こんらんの問い（既存の未解決。力で量が同じ場面だけ止めない） | 裁定が未解決（止める） | — | 同 `OtherPathsTest` |
| ログの監査（エンジンの答えを読まずに、はたらく力と弱点・抵抗力の当てはめを照らす。v0.101 の W21 の誤りの修正） | 実装済み・テスト済み・対戦で確かめた | 6 章 | tests/log_audit.py・同 `AuditTest`・`tools/existing_effect_games.py --batch v0.102` |
| 未対応の数（全対象 188・neo 86・拡張パック以外 102） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 4 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.101: ソーナンス・アンノーンK の 2 枚と、1 倍の反撃・エネルギーカードのトラッシュの事前の無効化

[counter-keep-energy-protection-v0.101.md](counter-keep-energy-protection-v0.101.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 2 枚の登録（写しの組 pool_v0_101。印刷の文面のまま正規化しない。めざめるパワーは説明文なし。アンノーンK は文字を合わせて 4 枚まで（共通の規定の再利用）） | 実装済み・テスト済み | kyuura 73a1690 の写し・v0.96 の deck_problems | test_counter_keep_energy_protection_v0_101.py `RegistrationTest` |
| カウンター（v0.45 の型の倍数 1。使ったときは効果だけ。次の相手の番に相手のワザの正の最終ダメージを受けたら持ち主がコイン、「おもて」なら受けた量を返す。HP で上限をつけない。そろってのきぜつは W24。v0.246 から、ほかのきぜつの判定の効果がなければ同じきぜつの処理） | 実装済み・テスト済み | 印刷の文面・v0.13・v0.45 の返す効果の規定の再利用 | 同 `CounterTest` |
| まねたワザとしてのカウンター（ゆびをふる・スケッチ） | エンジンの未対応（止める。既存の `UNSUPPORTED_COPIED_ATTACK`） | v0.31 の `SelfRetaliation.copy_problem` | 同 `CounterTest.test_copying_counter_stays_unsupported` |
| ［KEEP］（常にはたらく。特殊状態の条件なし。持ち主の場の今の姿がアンノーンのポケモンのエネルギーカードを、持ち主の相手が実際に使ったワザ・特殊能力・トレーナーでトラッシュする効果を、トラッシュの前になくす。共通の問い合わせ `energy_discard_void`） | 実装済み・テスト済み | 印刷の文面・v0.82 の原因の記録・v0.96 の名前のグループ | 同 `KeepAttackTest`・`KeepOtherCausesTest`・`KeepTrainerTest`・`KeepPowerAndMoveTest`・`KeepReturnTest` |
| KP1（トレーナーで守られる対象を選ぶ・どれもそう）・KP2（なくなるトラッシュだけを決めるコイン）・KP3（つけかえで受けずにトラッシュに置く） | 裁定が未解決（止める） | — | 同 |
| ログの監査（エンジンの答えを読まずに、はたらく［KEEP］・アンノーン・相手の効果を照らし、相手の効果のトラッシュがないことを確かめる） | 実装済み・テスト済み・対戦で確かめた | 6 章 | tests/log_audit.py・同 `AuditTest`・`tools/existing_effect_games.py --batch v0.101` |
| 未対応の数（全対象 192・neo 86・拡張パック以外 106） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 2 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.100: ドーブル・ムウマの 2 枚と、前の相手の番のワザの記録・ワザの効果による「きぜつ」

[sketch-perish-song-history-v0.100.md](sketch-perish-song-history-v0.100.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 2 枚の登録（写しの組 pool_v0_100。印刷の文面のまま正規化しない。やみのひとみは v0.3b の既存の型） | 実装済み・テスト済み | kyuura 73a1690 の写し | test_sketch_perish_song_history_v0_100.py `RegistrationTest` |
| 略号の訂正（v0.99 の PF1 → PFM1。v0.47 の PF1 と長い停止コードは変えない） | 確かめた | 2.1 節 | 同 `RegistrationTest.test_abbreviations_are_separated` |
| プレイヤーの番ごとの記録（`TurnAttack`・`TurnField`。宣言・切りかえ・番の最初・場に出たときに作る。スケッチのある対戦だけ。2 つ前の番まで。記録のない状態を「使わなかった」と読まない） | 実装済み・テスト済み | v0.62 の使った時点・p.310 | 同 `TurnHistoryTest`・`MidTurnStateTest` |
| スケッチ（前の相手の番に相手が使ったワザを、このカードのワザとして新しく処理する。必要なエネルギーはいらない。ほかの条件は免除しない（HC9）。場に出ていなければ失敗。SK1・SK2） | 実装済み・テスト済み | 印刷の文面・p.309・p.323・v0.31・v0.62 | 同 `SketchTest`・`SketchPresenceTest`・`CopyInteractionTest` |
| やみのひとみ・ほろびのうた（今ねむりで、前の自分の番にやみのひとみを受けていた相手は「きぜつ」する。受けた記録の意味は v0.62 のまま。決まらなければ PSG1） | 実装済み・テスト済み | 印刷の文面・p.309・p.322・v0.62・v0.72 | 同 `NightEyesTest`・`PerishSongTest`・`ReceivedRecordMeaningTest` |
| ワザの効果による「きぜつ」（ダメージではない。原因を `effect_ko` に残し、決定をまたいで運ぶ。こんじょう・ハチマキ・学習装置の候補にしない） | 実装済み・テスト済み（決定をまたぐ場面はテスト限定） | 6 章・p.323・p.324 | 同 `PerishSongTest`・`EffectKnockOutCauseTest` |
| 書き出しの形式 26（`turn_history`。形式 1〜25 は記録があると書き出さない）・観測・不変条件 | 実装済み・テスト済み | 7 章 | 同 `TurnHistoryTest`・tests/log_audit.py |
| ログの監査（前の相手の番のワザ・場に出た番・場にいたカード・受けたやみのひとみの組み立て直しと、スケッチ・ほろびのうたの結果） | 実装済み・対戦で確かめた | 10 章 | tests/log_audit.py・`tools/existing_effect_games.py --batch v0.100` |
| 未対応の数（全対象 194・neo 88・拡張パック以外 106） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 2 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.99: アンノーンP・H とタッツーの 3 枚と、受けたダメージの場所の履歴

[unown-perform-help-history-v0.99.md](unown-perform-help-history-v0.99.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 3 枚の登録（写しの組 pool_v0_99。印刷の文面のまま正規化しない。アンノーンP・H は文字を合わせて 4 枚まで（共通の規定の再利用）） | 実装済み・テスト済み | kyuura 73a1690 の写し・v0.96 の deck_problems | test_unown_perform_help_history_v0_99.py `RegistrationTest`・`DeckLimitTest` |
| 受けたダメージの場所の履歴（`AttackReceived.active_damage`。のせた時の場所で分ける。回復・入れ替えで変えない。特殊能力だけが読む対戦でも記録する。場所の分からない記録の写しは推測しない） | 実装済み・テスト済み | v0.62 の履歴・p.319・p.310 | 同 `DamagePlaceHistoryTest` |
| ［PERFORM］（常にはたらく。このカード自身の今持つ「めざめるパワー」に、前の相手の番にバトル場で受けたダメージを p.321 の 2 段階で加える。こんらんの 20 には加えない。両方の場所で受けていれば PFM1） | 実装済み・テスト済み | 印刷の文面・p.321・p.309・v0.27・v0.46 | 同 `BasicExamplesTest`・`PerformTest` |
| 「ひれがえし」（前の相手の番にワザによるダメージを受けていれば基本となるダメージに 10。場所を問わない。まねたワザでは使うポケモンの記録） | 実装済み・テスト済み | 印刷の文面・p.321・v0.62 | 同 `BasicExamplesTest`・`PerformTest` |
| ［HELP］（自分の番ごとに 1 回。このカードと E・L・P が自分のベンチにいるとき。手札をすべて見せずにもどして切り、もどした枚数を引く。手札 0 枚は HD2 の読み方で使える） | 実装済み・テスト済み | 印刷の文面・v0.54・v0.97 | 同 `HelpTest` |
| 書き出しの形式 25（受けた記録の場所。形式 20〜24 は場所の落ちる記録があると書き出さない）・観測・不変条件 | 実装済み・テスト済み | 6 章 | 同 `DamagePlaceHistoryTest`・tests/log_audit.py |
| ログの監査（受けたダメージの場所の組み立て直し・［PERFORM］の追加・「ひれがえし」の基本となるダメージ・［HELP］の順番と枚数） | 実装済み・対戦で確かめた | 9 章 | tests/log_audit.py・`tools/existing_effect_games.py --batch v0.99` |
| 未対応の数（全対象 196・neo 90・拡張パック以外 106） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 3 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.98: アンノーンB・Y・V・G の 4 枚

[unown-bear-yield-vanish-give-v0.98.md](unown-bear-yield-vanish-give-v0.98.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 4 枚の登録（写しの組 pool_v0_98。印刷の文面のまま。［GIVE］の半角のかぎかっこ・「一回」を正規化しない。デッキのアンノーンは文字を合わせて 4 枚まで（共通の規定の再利用）） | 実装済み・テスト済み | kyuura 73a1690 の写し・v0.96 の deck_problems | test_unown_bear_yield_vanish_give_v0_98.py `RegistrationTest`・`DeckLimitTest` |
| ［BEAR］（自分の番ごとに 1 回。自分の場の今の姿がアンノーンのポケモンのカウンター 1 個をこのカードへ。ダメージではない。残りHPが 10 なら使えない。このカード自身から選ぶのは BE1、どのアンノーンにもカウンターがないのは BE2） | 実装済み・テスト済み | 印刷の文面・GR-2000-P320-COUNTER-MOVE・v0.42 | 同 `BearTest` |
| ［YIELD］・［GIVE］（自分の番ごとに 1 回。コインの「おもて」で山札の「超」・基本エネルギーカード 1 枚を自分の場のアンノーン・ポケモンにつけて切る。［GIVE］はこのカードと I・V・E が自分のベンチにいるとき。選べるカード・つける先がなければ PW3（コインの前）。山札のレインボーエネルギーは RB2。うらのカードは FD1） | 実装済み・テスト済み | 印刷の文面・v0.85・v0.97 | 同 `YieldTest`・`GiveTest` |
| ［VANISH］（手札から場に出したときだけ。コインの「おもて」で、このカード以外の自分の場のアンノーンについているカードをすべてトラッシュしてから手札にもどす。きぜつではない。ほかのアンノーンがいないのは VN1。うらのカードは FD1、はなれられないバトル場のポケモンは AL2） | 実装済み・テスト済み | 印刷の文面・v0.43・v0.52・v0.82・v0.93 | 同 `VanishTest` |
| ベンチの文字の条件の共通の確かめ（`require_bench_letters`。v0.97 の［FIND］・［JOIN］から分けた。動きは同じ） | 実装済み・テスト済み | v0.97 | test_unown_idfnj_powers_v0_97.py `FindJoinTest`・同 `GiveTest` |
| ログの監査（［BEAR］の移動元・残りHP・移動先、［YIELD］・［GIVE］のコインのあとの付与、［VANISH］のコイン → トラッシュ → 手札にもどす） | 実装済み・対戦で確かめた | 9.2 節・9.3 節 | tests/log_audit.py・`tools/existing_effect_games.py --batch v0.98` |
| 未対応の数（全対象 199・neo 93・拡張パック以外 106） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 4 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.97: kyuura のアンノーンの調査の取り込みと、アンノーンI・D・F・[N]・[J] の 5 枚

[unown-research-idfnj-v0.97.md](unown-research-idfnj-v0.97.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 写しの元・研究の基準を kyuura 73a1690 に上げる移行（移行の連鎖・段ごとの比べ・カードの画像による修正 `card_image_check` の出どころ・kyuura の論点の事例のうちエンジンの裁定 id のないもの・`issue_not_in_index`） | 実装済み・テスト済み（写しの 1,169 枚の値は変わらない） | kyuura 73a1690 の台帳・研究の記録 | test_unown_research_idfnj_v0_97.py |
| デッキの規定（I・D・F は訂正されたルール文で上限 4 を持つ。文字を合わせて 4 枚まで） | 実装済み・テスト済み | CR-UNOWN-DECK-LIMIT-ALL-LETTERS・p.308 | test_unown_idfnj_powers_v0_97.py `DeckLimitTest` |
| ［INCREASE］（手札から場に出したときだけ。ベンチに空きがなければ機会がない。山札の「アンノーン」をちょうど 1 枚ベンチに出して切る。選べるカードがなければ PW3） | 実装済み・テスト済み | 印刷の文面・v0.43・v0.96 | 同 `IncreaseTest` |
| ［FIND］・［JOIN］（自分の番ごとに 1 回。このカードと決まった文字が自分のベンチにいるとき。山札のトレーナーカード・たねポケモンか進化カードを見せて手札に加えて切る。選べるカードがなければ PW3） | 実装済み・テスト済み | 印刷の文面・v0.43 | 同 `FindJoinTest` |
| ［DARK df］・［NORMAL df］（持ち主の場のアンノーンが悪・無色のポケモンから受けるワザのダメージ -30。自身は 8 段階・ほかは 6 段階。同じ力の 2 匹以上で読み方が結果を変えれば DF1。特殊能力のダメージは DF2） | 実装済み・テスト済み | CR-UNOWN-DF-…・p.321 | 同 `DarkNormalDfTest` |
| 効果を除くワザ（スピードスターの SS1 にコードを付けた・ブラッキーの FA1・ヤミカラスは受けるポケモン自身の効果だけを除き SS1 の比べを外した） | 実装済み・テスト済み（ヤミカラスは意図した既存の動きの変化） | v0.60・v0.89・v0.92 | 同 `IgnoredEffectsTest` |
| ログの監査（［DARK df］・［NORMAL df］の 6・8 段階・［INCREASE］の機会と山札からベンチ・［FIND］・［JOIN］の山札から手札。効果を除くワザで受けるポケモン自身の効果を予想しない（既存の穴）） | 実装済み・対戦で確かめた | 13.2 節・13.3 節 | tests/log_audit.py・`tools/existing_effect_games.py --batch v0.97` |
| 未対応の数（全対象 203・neo 97・拡張パック以外 106） | 確かめた | kyuura data/engine_targets.json（73a1690）から今の登録を差し引いた数 | test_catalog_contract.py |
| 5 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない（I・D・F のルール文は kyuura が画像で埋めた値） | — |

## v0.96: アンノーン 7 枚と遺跡の石版 2 枚

[unown-family-powers-v0.96.md](unown-family-powers-v0.96.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 「アンノーン」の名前のグループ（「アンノーンT」「アンノーン[O]」の書き方・ルール文の「デッキに4枚まで」を合わせた枚数に当てはめる。同じ名前の 4 枚・ひかるポケモンの 1 枚は今までどおり） | 実装済み・テスト済み（デッキの規定。場の数の制限ではない） | カードのルール文・p.308 | test_unown_family_powers_v0_96.py `NameGroupTest`・`DeckLimitTest` |
| 場の「アンノーン」を今の姿で決める（［へんしん］のメタモンを含む。うらのカードは名前のグループを読めない FD1） | 実装済み・テスト済み | v0.49・v0.67 | 同 `DeckLimitTest`・`ReassureTest` |
| ［ENGAGE］（手札から場に出したときだけ。おたがいのプレイヤーがそれぞれもどすかを決める。もどしたら切って 4 枚引く（引けるだけ）。手札 0 枚の「もどす」は EG1） | 実装済み・テスト済み（順番・もどす位置は実装上の読み方） | 印刷の文面・p.312・v0.84 | 同 `EngageTest` |
| ［REASSURE］（手札から場に出したときだけ。自分の場の「アンノーン」全員のダメージカウンターをすべてとりのぞく） | 実装済み・テスト済み | 印刷の文面・v0.86 | 同 `ReassureTest` |
| ［OBSERVE］（相手の山札の上からちょうど 5 枚を見る。並べかえない。0 枚は PW3・1〜4 枚は OB1）・［SEARCH］（自分のサイドを 1 枚選んで見る） | 実装済み・テスト済み | 印刷の文面・v0.47・v0.95 | 同 `ObserveTest`・`SearchTest` |
| ［LAUGH］（「おもて」なら、おたがいに相手の山札を切る）・［TELL］（「おもて」なら、おたがいに相手の手札を見る） | 実装済み・テスト済み（順番は実装上の読み方） | 印刷の文面・v0.54 | 同 `LaughTest`・`TellTest` |
| ［ZOOM］（ベンチにいるあいだ、自分のバトル場のアンノーンの「にげる」エネルギーをなくす。ふうせんのみのトラッシュ・BB1 は当てはめない。増やす効果との重なりは CP2） | 実装済み・テスト済み | 印刷の文面・v0.46・v0.81 | 同 `ZoomTest` |
| 遺跡の石版（ベンチに空きがなければ使えない。山札の「アンノーン」をちょうど 1 枚ベンチに出して切る。選べるカードがなければ ST1） | 実装済み・テスト済み | 印刷の文面・v0.53・v0.80 | 同 `RuinWallTest` |
| 未対応の数（全対象 208・neo 100・拡張パック以外 108） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 9 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.95: 手札・山札の閲覧とカード移動の 11 枚

[private-looks-deck-movement-v0.95.md](private-looks-deck-movement-v0.95.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 手札・山札を 1 回見る処理・見たカードを動かす処理の共通化（`zones.look_at_hand`・`opponent_hand_card_to_deck` の出どころ・`return_attached_trainer_to_deck`） | 実装済み・テスト済み（トレーナーのログの形は同じ） | — | test_private_looks_deck_movement_v0_95.py `LookHandTest` |
| 見えないカードで決まる値を先読みですべて試す（`Resolution.hidden_choice`）・見る前の受け付けと観測が見えない情報によらない・受けなかったダメージの量を観戦者に見せない | 実装済み・テスト済み | — | 同 `PoltergeistTest`・`MagmaRushTest`・`ThreatenTest` |
| さぐる・とうし・ポルターガイスト（0 枚は基本となるダメージ 0）・マインドショック・ナイトメア・あやしいひかり・クイックアタック・にだんづき | 実装済み・テスト済み | 印刷の文面・p.309・p.321 | 同 `LookHandTest`・`PoltergeistTest`・`TextTest` |
| おどす（トレーナーカードがなければもどさずに切る）・［みやぶる］（「あれば」。なければ切らない） | 実装済み・テスト済み（もどさずに切る・もどす山札は実装上の読み方） | 印刷の文面・v0.55・v0.75・v0.79 | 同 `ThreatenTest`・`GlaringGazeTest` |
| みらいよち（ちょうど 3 枚。少ない山札は LT1） | 実装済み・テスト済み | 印刷の文面・v0.47・v0.83 | 同 `ProphecyTest` |
| もやす・［わるぢえ］（山札 0 枚は PW3。切るかを選ぶ） | 実装済み・テスト済み（「うら」で聞かないのは MB1 の読み方） | 印刷の文面・v0.47・v0.53 | 同 `ScorchTest`・`CunningTest` |
| マグマラッシュ・やまくずし（カードの枚数・HC6・FV1・ポケモンタワー・今トラッシュしたカードだけ）と、マグマふんしゅつの同じ数え方 | 実装済み・テスト済み（マグマふんしゅつの FV1 は意図した既存の動きの変化） | 印刷の文面・p.309・v0.31・v0.73・v0.74・v0.85 | 同 `MagmaRushTest`・`LandslideTest` |
| とりさる（ついているトレーナーだけ・受けない状態なら何もしない・選べなければもどさずに切る） | 実装済み・テスト済み（もどさずに切るのは実装上の読み方） | 印刷の文面・p.309・v0.40・v0.75・v0.79 | 同 `SnatchTest` |
| 未対応の数（全対象 217・neo 106・拡張パック以外 111） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 11 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.94: 入れ替え・帰還のワザの 13 枚

[switch-return-attacks-v0.94.md](switch-return-attacks-v0.94.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 前段: 裁定の記録先（rules-2000-02-14.md）から v0.93・v0.94 の論点・実装上の読み方へ辿る節 | 直した | — | test_switch_return_attacks_v0_94.py `RulesDocumentTest` |
| 前段: ふきとばしの型（`DamageAndForceSwitch`）の照合を全文に（既存の 9 登録・7 通りの処理用の全文となげとばす。きつねびを通さない） | 直した | 印刷の文面・p.19 の最新の説明 | 同 `StrictForceSwitchTextTest` |
| このゆびとまれ（ワザを使ったプレイヤーが選ぶ・控えがいなければ使えない）・ひとみでさそう（使える）・ほえる（コインの「おもて」で相手が選ぶ）・なげとばす | 実装済み・テスト済み | 印刷の文面・p.309・p.323・p.325 | 同 `LureTest`・`TemptingEyesTest`・`RoarTest`・`SeethingAngerAndFlingTest` |
| たつまきおこし・こうそくスピン（相手 → 自分の順。片側の控えがない・はなれられないだけで、もう一方を止めない。入れ替えごとの反応） | 実装済み・テスト済み | 印刷の文面・p.309 | 同 `SwitchBothTest` |
| はしゃぐ（必ず自分を入れ替える。0 匹の答えはない）・じたばた・いかりばくはつ | 実装済み・テスト済み（はしゃぐの選ぶプレイヤーは実装上の読み方） | 印刷の文面・p.321 | 同 `FrolicTest`・`FlailTest`・`SeethingAngerAndFlingTest` |
| フローラルスピン（ダメージのあとの 1 枚のコイン）・ふんだりけったり（ダメージの前の 1 枚のコイン）と、コインが決める有効な要素の評価（AL2・HC3） | 実装済み・テスト済み | 印刷の文面・p.309・p.321 | 同 `FloralSpinTest`・`TrampleTest`・`CoinAl2ScopeTest` |
| きつねび（ダメージの前の任意の入れ替え。入れ替えない答え・新しい対戦ポケモンへのダメージ・反応・T27・RX1・控えごとの先読み） | 実装済み・テスト済み（入れ替わらないときのダメージの対象は v0.40 の DO3 と同じ読み方） | 印刷の文面・p.309 | 同 `FoxFireTest`・`HiddenCardTest` |
| RX1 をワザの効果の入れ替え（ひきずりだす・さそってとかす）にも当てはめた | 意図した既存の動きの変化 | v0.65 の RX1 | 同 `DragOutTransformTest` |
| すくいなげ（控えがいなければワザの失敗・「おもて」で手札にもどす（きぜつではない）・「うら」で相手が選ぶ入れ替え・AL2・HC3・NT2）・きょだいなキバ | 実装済み・テスト済み | 印刷の文面・p.309・p.323 | 同 `TuskTossTest` |
| 未対応の数（全対象 228・neo 113・拡張パック以外 115） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.93: バトル場をはなれられない効果と続くワザの制限の 9 枚

[active-leave-locks-v0.93.md](active-leave-locks-v0.93.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 「バトル場をはなれられない」効果（期間・きぜつの例外・発生源がバトル場にいるかぎり。「にげる」の禁止と分け、すべての移動の経路で移動の前に確かめる） | 実装済み・テスト済み | 印刷の文面・p.309・p.311・p.322・p.323・p.325 | test_active_leave_locks_v0_93.py `LeaveLockTest`・`MovePathTest`・`OpponentLockedTrainerTest` |
| きぜつ（例外を書いた効果はきぜつの処理を止めない。書いていない効果は AL1。ワザのあとの窓・ポケモンチェックのダメージの前） | 実装済み・テスト済み（AL1 は裁定が未解決） | 印刷の文面・p.323 | 同 `KnockOutTest` |
| からまるいと・からみつく（モンジャラ）・ねばるみつ（1 枚のコインで +10 と禁止。HC3）・へんなこな | 実装済み・テスト済み | 印刷の文面・p.321 | 同 `LeaveLockTest`・`StickyNectarTest`・`StrangePowderTest` |
| くいつく（発生源がバトル場にいるかぎり。はなれたら印、もどれば JC1、姿が変われば JC2）・いやなおと（アリゲイツ） | 実装済み・テスト済み | 印刷の文面 | 同 `JawClampTest` |
| からめとる（ワザを使ったプレイヤーが選ぶ。入れ替えたときだけ新しく出てきたポケモンをマヒ。控えがいなければワザの失敗）・どくしばり（どくと、別のコインの禁止） | 実装済み・テスト済み | 印刷の文面・p.309・p.323 | 同 `EntangleTest`・`EntangleResumeTest`・`PoisonBindTest`・`HiddenCardTest` |
| こおりつかせる（以後ワザを使えない。受けたポケモンがはなれる・進化・退化で消える）・ふぶき | 実装済み・テスト済み | 印刷の文面・p.310・p.322・p.324 | 同 `FreezeTest` |
| かぶりつく（次の相手の番の「にげる」の禁止と手順 4 のコイン。発生源か受けたポケモンがはなれたら両方消える。退化ではがれたら CJ1。AC6・AC13） | 実装済み・テスト済み | 印刷の文面・p.309 | 同 `ClampingJawTest` |
| からみつく（オクタン）・オクタンほう（以後ワザを使うたびのコイン。1 回で消えない） | 実装済み・テスト済み | 印刷の文面 | 同 `OctazookaTest` |
| へんなこな・オクタンほうの全文の追加と、似た文面の取りちがえの拒否 | 実装済み・テスト済み | 印刷の文面 | 同 `TextCheckTest` |
| くろいまなざしの短い論点名の訂正（ML1 → ML2。公開コード・論点・件数は同じ） | 直した | — | 同 `MeanLookLabelTest` |
| AL1・AL2・AL3・JC1・JC2・CJ1 | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 |
| 未対応の数（全対象 241・neo 116・拡張パック以外 125） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 9 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.92: 能力の消去・続く制限の 8 枚

[power-suppression-lasting-locks-v0.92.md](power-suppression-lasting-locks-v0.92.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 期間と消える契機を明示した持続する効果（はたらき始める番・最後の番・発生源・`SOURCE_LEAVES_ACTIVE`。いるかぎりの問い合わせとはなれた時点の消去を分ける。もどっても復活しない） | 実装済み・テスト済み | 印刷の文面・p.310・p.322・p.323・p.324 | test_power_suppression_lasting_locks_v0_92.py `LifetimeTest`・`MeanLookTest`・`LeerUntilLeaveTest` |
| こわいかお（1 枚のコインでワザと「にげる」の両方。既存の CannotAttack・CannotRetreat）・いとをはく | 実装済み・テスト済み | 印刷の文面 | 同 `ScaryFaceTest`・`StringShotTest` |
| クモのす（「以後」。発生源がはなれても消えない）・くろいまなざし（発生源がバトル場にいるかぎり。自分か相手がはなれたら消える） | 実装済み・テスト済み | 印刷の文面・p.311・p.322・p.325 | 同 `SpiderWebTest`・`MeanLookTest` |
| きゅうけつどく（ダメージ → 与えたダメージの半分の回復 → どく。相手がきぜつしても回復し、どくにしない。与えなかったときは Z23） | 実装済み・テスト済み | 印刷の文面・p.309 | 同 `PoisonBiteTest` |
| 与えたダメージの半分を回復する型の照合（既存の 5 つの全文だけ） | 実装済み・テスト済み | 印刷の文面 | 同 `TextCheckTest` |
| いやなおと（p.321 の 8 段階の +20。期間は文面ごと。順番の決定・0 以下・こんらん・重なり） | 実装済み・テスト済み（「ワザによるダメージ」の範囲は実装上の読み方） | 印刷の文面・p.321・p.322 | 同 `ScreechTest` |
| だましうち（選んだポケモン自身の持っている効果だけを除く。FA1 なし） | 実装済み・テスト済み | 印刷の文面・p.321 | 同 `FeintAttackHeldTest` |
| にらみつける（ヨーギラス。発生源か受けたポケモンがはなれたら消える）・にらみつける（ハッサム。v0.76 の型と SG1）・かげしばり | 実装済み・テスト済み | 印刷の文面 | 同 `LeerUntilLeaveTest`・`ShadowBindTest` |
| やみのはどう（次の相手の番の終わりまで、おたがいの場の特殊能力を止める。プレイヤーの期限のある効果。かがくへんかガスも止まる） | 実装済み・テスト済み（発生源がはなれても消えないのは実装上の読み方） | 印刷の文面・p.312 | 同 `DarkWaveTest`・`HiddenCardTest` |
| ふしぎなガスがはたらいている側の特殊能力の宣言の拒否（v0.87 の受け付けの誤りの修正） | 実装済み・テスト済み | 印刷の文面 | 同 `DarkWaveTest.test_strange_gas_now_refuses_declared_powers` |
| メタルニッパー（30 + 10 × おもての数。先読みの組のキー・境界と実際のダメージを同じ式で） | 実装済み・テスト済み | 印刷の文面・p.321 | 同 `MetalPincerTest` |
| DW1・DW2・DW3・ML2 | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 |
| 未対応の数（全対象 250・neo 122・拡張パック以外 128） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 8 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.91: 残りのマーカーのポケモン 3 枚とヒノアラシ

[marker-check-field-reset-v0.91.md](marker-check-field-reset-v0.91.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| くろこげマーカー・ひらいしんマーカー（v0.90 のマーカーの種類。ベンチ・入れ替えで残し、進化・退化で取りのぞく） | 実装済み・テスト済み | 印刷の文面・p.310・p.311・p.322・p.324 | test_marker_check_field_reset_v0_91.py `MarkerKindsTest` |
| えんまく（効果は 1 回で消えない。マグマラシ・ヒノアラシ） | 実装済み・テスト済み | 印刷の文面 | 同 `SmokescreenTest` |
| やきこがす（のっていなければコイン。ダメージの防止と効果の防止を分ける） | 実装済み・テスト済み | 印刷の文面・p.309・p.321 | 同 `CharPlacementTest` |
| ポケモンチェックの 1 のくろこげマーカーのコインと 20（弱点・抵抗力・特殊能力・その他の効果に関係なく）。きのみ・悪エネルギー・途中のきぜつ・［ずらかる］との比べはコインの前 | 実装済み・テスト済み | GR-2000-P323-POKEMON-CHECK・印刷の文面 | 同 `CharCheckTest`・`CharBoundaryTest` |
| ひらいしん（相手の場から選んだ個体。のっていなければ 1 つ）・かみなりショック（目安 + マーカーのポケモンに弱点・抵抗力を計算する 20） | 実装済み・テスト済み | 印刷の文面・p.320 | 同 `LightningRodTest` |
| ハイパーテクスチャー（とりのぞく → 色を選ぶ → のせる。決定の再開・保存） | 実装済み・テスト済み | 印刷の文面 | 同 `HyperTextureTest` |
| オールクリア（場のトレーナー・特殊状態・持続する効果・マーカーとカウンター。ワザを使っているあいだの特殊能力の抑止） | 実装済み・テスト済み（期間・「その他の効果」の範囲は実装上の読み方） | 印刷の文面・p.312・p.324 | 同 `AllClearTest`・`AllClearBoundaryTest`・`HiddenCardTest` |
| KK1・HR1・HX1・ZC1・ZC2・ZC3 | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 |
| まねたワザ（ゆびをふる）・決定の保存と再開 | 実装済み・テスト済み | — | 同 `CopyTest`・`DecisionPersistenceTest` |
| 未対応の数（全対象 258・neo 128・拡張パック以外 130） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 4 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.90: マーカー・ダメージカウンター以外のカウンターのポケモン 7 枚

[markers-counters-v0.90.md](markers-counters-v0.90.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| v0.89 の ruff の指摘 TRY004 2 件（型の誤りを `TypeError` に） | 実装済み・テスト済み | 不具合の修正 | test_markers_counters_v0_90.py `RuffFixTest` |
| マーカー・カウンターの状態（`PokemonInPlay.markers`）と共通の処理（のせる・数える・のせ替える・取りのぞく）。書き出しの形式 24・観測・不変条件・ログの監査 | 実装済み・テスト済み | 印刷の文面 | 同 `MarkerStateTest` |
| 消える契機（にげる・入れ替え・バトル場に出すでは残す。進化・退化で取りのぞく。場をはなれたらなくなる。特殊状態・かがくへんかガス・発生源・ばける・［へんしん］では変えない） | 実装済み・テスト済み | p.310・p.311・p.322・p.324（GR-2000-P310-EVOLUTION・P311-RETREAT・P322-PERSISTENT-EFFECTS・P324-DEVOLUTION。退化は実装上の読み方） | 同 `LifecycleTest` |
| ベトベトマーカーの「にげる」のエネルギー（［ねんちゃくえき］と同じ増やす数） | 実装済み・テスト済み | 印刷の文面・v0.46 | 同 `StickyFluidTest` |
| ほねカウンター（ほねさがし・ほねこんぼう・ボーンキラー）・たべものカウンター（たべる・ころがる）。相手のワザとして使うときは使ったポケモンのものを読む | 実装済み・テスト済み | 印刷の文面 | 同 `BoneCounterTest`・`FoodCounterTest` |
| のろいマーカーの弱点の「×4」（ワザのダメージの 3 段階。「うら」が出るまで投げるコインの先読みも同じ数） | 実装済み・テスト済み | 印刷の文面・GR-2000-P321-DAMAGE-ORDER | 同 `CurseTest` |
| 色マーカー（ペイント。タイプだけを変える。特殊能力で変えた色といっしょなら CM1） | 実装済み・テスト済み | 印刷の文面 | 同 `PaintTest` |
| かんぜんかいふく（エネルギーカードをすべてトラッシュ → ダメージカウンターとマーカー → どく・こんらん）・サイコブラスト | 実装済み・テスト済み | 印刷の文面 | 同 `FullRecoveryTest` |
| CM1（色マーカーと特殊能力で変えた色）・KR1（かんぜんかいふくとほかのカウンター） | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 `PaintTest`・`FullRecoveryTest` |
| のろいマーカーとこんらんの 20（自分の弱点が当てはまるときだけ既存の UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS） | 裁定が未解決（既存の問い） | p.309・p.321・p.322 | 同 `CurseTest` |
| 取りのぞく数の決定（`SELECT_MARKER_COUNT`）の再開・複製・保存・不正な答え | 実装済み・テスト済み | — | 同 `DecisionPersistenceTest` |
| 未対応の数（全対象 262・neo 130・拡張パック以外 132） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 7 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.89: 対象を選ぶダメージ・選べる回復のポケモン 17 枚

[selected-target-damage-v0.89.md](selected-target-damage-v0.89.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 選ぶ対象の共通の処理（範囲・選ぶプレイヤー・時点を別々に表す。選んだ個体を番号と持ち主で運ぶ。場をはなれた個体にすり替えない） | 実装済み・テスト済み | 印刷の文面 | test_selected_target_damage_v0_89.py `ChooseTargetTest`・`DecisionPersistenceTest` |
| 選ぶと止めるポケモン（コインがダメージだけを決める・JS1・FA1・数え方・HC3・T19b） | 実装済み・テスト済み | 既存の問い（v0.4b・JS1・T19b・HC3・TE1・RB1・BZ2・MEC1・CE1・CE2）と FA1 | 同 `LongShotTest`・`BoneTossAndCatPunchTest`・`FeintAttackTest`・`ShockStorageTest`・`MicrowaveTest` |
| 「弱点・抵抗力・特殊能力・その他の効果」に関係なく与えるダメージを控えポケモンにも（だましうち） | 実装済み・テスト済み | 印刷の文面・v0.60 のスピードスター | 同 `FeintAttackTest` |
| FA1（だましうちの除く効果の範囲） | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 `FeintAttackTest` |
| ワザ 26（だましうち・てっぽうみず・ロングショット・だくりゅう・マジックダーツ・ろうでん・マイクロウェーブ・きずをなめる・のびるベロ・ねらいだま・きあいだま・ほねをなげる・ねこパンチ・ライトニングバーン・らくらい・サンダークラッシュほか） | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面 | 同 各ワザのクラス・`TextVariantTest` |
| v0.43〜v0.88 の相手の場のポケモンを選ぶダメージの移行（選んだ相手の対戦ポケモンへの順番・お上品攻撃の決定。こばんなげのコインの前の確かめ） | 実装済み・テスト済み | 意図した変化（docs 6 章） | 同 `ChooseOpponentPokemonTest` |
| 未対応の数（全対象 269・neo 130・拡張パック以外 139） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | test_catalog_contract.py |
| 17 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.88: ポケモンのタイプとエネルギーの色を変える特殊能力、色を選ぶ・数えるワザの 11 枚

[type-energy-colors-v0.88.md](type-energy-colors-v0.88.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| v0.85 の 6 か所の `is_face_down` の引数（場にうらのカードがあると `AttributeError`） | 実装済み・テスト済み | 不具合の修正 | test_type_energy_colors_v0_88.py `FaceDownArgumentRegressionTest` |
| v0.87 の［ぶんれつ］の決定の観測（`DECK_REVEALING_KINDS`・監査の一覧） | 実装済み・テスト済み | 不具合の修正 | 同 `SplitObservationRegressionTest` |
| きぜつのあとの記録を読み飛ばす確かめ（「ふしちょう」とリサイクルエネルギー・［せんすい］の `target_gone`） | 実装済み・テスト済み | 不具合の修正 | 同 `KnockOutBookkeepingRegressionTest` |
| 色を変える効果の記録（`GameState.color_effects`。形式 23。番の終わり・ねむり・マヒ・こんらん・発生源がはなれたら消える） | 実装済み・テスト済み | 印刷の文面 | 同 `SubmergeTest`・`EnergyConverterTest`・`SerializationTest` |
| 色の層（印刷の色・エネルギーの今の色と個数・今のタイプ。「「X」エネルギー」と「「X」エネルギーカード」） | 実装済み・テスト済み | 印刷の文面 | 同 `EnergyConverterTest`・`PhotosynthesisTest`・`RainbowBurnTest` |
| ［すいりょくはつでん］（ワザの宣言といっしょ）・［せんすい］・［エナジーコンバーター］・こうごうせい・［でんじりょく］ | 実装済み・テスト済み | 印刷の文面 | 同 `HydroelectricTest`・`SubmergeTest`・`EnergyConverterTest`・`PhotosynthesisTest`・`MagneticForceTest` |
| コアストリーム・レインボーウェーブ・レインボーバーン・テクスチャー2・テクスチャーマジック・デルタビーム・プラズマ・3Dアタック | 実装済み・テスト済み | 印刷の文面 | 同 `CoreStreamTest`・`RainbowWaveTest`・`RainbowBurnTest`・`TextureTest`・`OtherAttacksTest` |
| CE1・CE2・CE3 | 裁定が未解決（読み方で結果が変わるときだけ止める） | — | 同 |
| 色の読み方の組が 256 を超える支払い | エンジンの未対応（`UNSUPPORTED_COLOR_READINGS_LIMIT`） | — | — |
| 未対応の数（全対象 286・neo 132・拡張パック以外 154） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 11 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.87: 場の移動・ダメージへの反応と、控えの保護・「にげる」の禁止のポケモン 14 枚

[movement-damage-reactions-v0.87.md](movement-damage-reactions-v0.87.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 場の移動の事実と反応の段（`movement.py`。同じ時点の順番・ワザの途中の段・トレーナーの決定をもどす段） | 実装済み・テスト済み | GR-2000-P325-SAME-TIMING | test_movement_damage_reactions_v0_87.py `SpikesTest`・`MagmaPoolTest`・`AttackTest` |
| ［まきびし］・［やけのこり］・［ヒートプレート］（爆発ジムとの順番。登場時のダメージのきぜつ） | 実装済み・テスト済み | 印刷の文面 | 同 `SpikesTest`・`MagmaPoolTest`・`HotPlateTest` |
| ［ショックボム］（v0.241 から 20 に弱点・抵抗力を計算せず、Z9 で止めない。v0.240 までは Z9 を最終の量で比べた）・［どくのたいえき］・［ぶんれつ］（要素のあいだの任意の決定） | 実装済み・テスト済み | v0.10 の読取記録（p.20・p.138）・印刷の文面 | 同 `ShockBlastTest`・`PoisonFluidTest`・`SplitTest` |
| ［マグネット］・［やみのちから］（育て屋さんの使用中に相手のバトル場が空く） | 実装済み・テスト済み | 印刷の文面・v0.43 の場に出たときの特殊能力 | 同 `MagnetTest`・`DarkPowerTest` |
| ［オーロラヴェール］・［もぐる］・［とおせんぼ］ | 実装済み・テスト済み | 印刷の文面 | 同 `AuroraVeilTest`・`DigUnderTest`・`GuardTest` |
| ワザ 14（こうそくスピン・ふしぎなガス・ねころぶなど）と `DamageAndSelfSleep` の全文の検査 | 実装済み・テスト済み | 印刷の文面 | 同 `AttackTest`・`TextCheckTest` |
| 要素のあいだの決定のあとに、前のダメージの結果を読む要素（続きの情報 `damage_results`） | 実装済み・テスト済み | 対戦の検証で見つけた内部エラーの修正 | 同 `SplitTest` |
| HP1・MG1・MG2・SB1 | 裁定が未解決（止める） | — | 同 |
| 未対応の数（全対象 297・neo 137・拡張パック以外 160） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 14 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |

## v0.86: 登場・エネルギー・進化への反応 13 枚

[entry-energy-evolution-reactions-v0.86.md](entry-energy-evolution-reactions-v0.86.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| 同じ時点の反応の順番（番のプレイヤーが決める）と、決定をまたぐ続き（`followup`） | 実装済み・テスト済み | GR-2000-P325-SAME-TIMING | test_entry_energy_evolution_reactions_v0_86.py `SameTimingTest` |
| ［エナジーしんか］・［れんさしんか］（山札から進化。通常の進化の制限。候補がなくても決定を出す） | 実装済み・テスト済み | 印刷の文面・GR-2000-P310-EVOLUTION | 同 `EnergyEvolutionTest`・`ChainReactionTest`・`MoreRoutesTest` |
| ［おたけび］（今回トラッシュした炎だけ。使用中のトレーナーを使い終えてから番を終える） | 実装済み・テスト済み | 印刷の文面・v0.31 の HC6 | 同 `HowlTest` |
| ［タマゴうみ］・［いやしのかぜ］・［とつぜんかみつく］（育て屋さんの使用中のきぜつのあと、トレーナーにもどる） | 実装済み・テスト済み | 印刷の文面・v0.43 の場に出たときの特殊能力 | 同 `EntryHealDamageTest` |
| ［いなびかり］（かならずはたらく。相手が控えを選ぶ。つける前の特殊状態）・［かんでん］（特殊能力のダメージ 10。v0.251 から、はたらきうる個体が 2 匹以上でも 1 匹分だけで、発生源は場の並びで最初のはたらきうる個体。v0.86〜v0.250 は CV1 で止めた。プレイ用の実装解釈。[v0.251](conductivity-single-source-v0.251.md)） | 実装済み・テスト済み | 印刷の文面・v0.251 の実装解釈 | 同 `LightningBurstTest`・`ConductivityTest`・test_conductivity_single_source_v0_251 |
| ［はしりさる］・ほのおのまもり・［クリスタルボディ］・［ソーラーパワー］ | 実装済み・テスト済み | 印刷の文面・v0.80 のエフェクトガードの窓 | 同 `BoltTest`・`ProtectiveFlameTest`・`CrystalBodyTest`・`SolarPowerTest` |
| ワザ 14（ダークドレイン・こうしゅうは・スタンウェーブ・ショックボルト・ぐれんのほのお・オーロラウェーブ・ほのおのまもりなど） | 実装済み・テスト済み | 印刷の文面 | 同 `AttackTest`・`TextCheckTest` |
| RA1・RA2・OT1・BT1・PL1・SO1（CV1 は v0.251 から止めない。研究の問いは未解決のまま） | 裁定が未解決（止める） | — | 同 |
| ワザの途中に手札からつけたときの［いなびかり］・［かんでん］（`UNSUPPORTED_ENERGY_REACTION_DURING_ATTACK`） | エンジンの未対応（止める） | — | — |
| 未対応の数（全対象 311・neo 140・拡張パック以外 171） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 13 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| ランターン・ポリゴン2 の色の変換、でんせつのからだ、ベイビィ・アンノーン、ひかるバンギラス・ファイヤー ES2-005／QSG-055・怪電波マシーン、所有権の交換・相棒・保留のウィンディ | 未対応（今回の範囲の外） | — | — |

## v0.85: 進化したときの特殊能力・エネルギーを動かす特殊能力のポケモン 13 枚と、ミラクルエネルギー

[entry-powers-energy-lifecycle-v0.85.md](entry-powers-energy-lifecycle-v0.85.md)。

| 項目 | 状態 | 根拠 | テスト |
|---|---|---|---|
| ［あばれんぼう］（かならずはたらく。手札から重ねる進化のあと。山札が足りなければ重ねる前に HC6） | 実装済み・テスト済み | 印刷の文面・v0.31 の HC6 | test_entry_powers_energy_lifecycle_v0_85.py `BerserkTest` |
| ［ハーブのかおり］・［ファイヤーブースト］（場に出たときに使える） | 実装済み・テスト済み | 印刷の文面・v0.43 の場に出たときの特殊能力 | 同 `HerbalScentTest`・`FireBoostTest` |
| ［おいしげる］（「草」エネルギーカードを「草」2 個ぶん。決まらないカードは支払い・個数が変わるときだけ止める） | 実装済み・テスト済み | 印刷の文面・v0.78 のエネルギーの単位 | 同 `WildGrowthTest` |
| ［ファイヤーリチャージ］・［どしゃぶり］・［ファイヤーレイズ］ | 実装済み・テスト済み | 印刷の文面 | 同 `FireRechargeTest`・`DownpourTest`・`FireRaiseTest` |
| ［どしゃぶり］の 1 回の使用で 1 枚 | 実装上の読み方 | NIP2X-001 の文面の「1枚選び」 | 同 `DownpourTest` |
| せいでんき・あまいかおり・いかりのキバ・しんぴのこな・かえんぐるま・まきこむ・ぎゃくりゅう・ほのおのうず | 実装済み・テスト済み | 印刷の文面・RUL-ENERGY-DISCARD-ATTACKS | 同 `StaticElectricityTest`・`AttackTest` |
| ミラクルエネルギー（すべての色 2 個ぶん・つける先の制限・番の終わりのトラッシュ・「ひかる」「やさしい」でなくなったときのトラッシュ） | 実装済み・テスト済み | 印刷の文面・v0.82 の共通の処理 | 同 `MiracleEnergyTest` |
| ミラクルエネルギーを「「X」エネルギー(カード)」として数える・選ぶ（MEC1） | 裁定が未解決（止める） | — | 同 |
| ［きせきのかぜ］の間のミラクルエネルギーのトラッシュの時・つけること（MEW1） | 裁定が未解決（止める） | — | 同 |
| 決定を待つ間にミラクルエネルギーのトラッシュの時が来る（`UNSUPPORTED_MIRACLE_ENERGY_DURING_EFFECT`） | エンジンの未対応（止める） | — | — |
| ポケモン 13 枚のワザ 17・特殊能力 9・特殊エネルギー 1 | 実装済み・テスト済み | kyuura data/cards.json（7d3f4ca）の印刷の文面 | 同 `RegistrationTest` |
| 未対応の数（全対象 324・neo 148・拡張パック以外 176） | 確かめた | kyuura data/engine_targets.json（7d3f4ca）から今の登録を差し引いた数 | 同 `RegistrationTest` |
| 14 枚の外部照合（pcg-search.com・カードの画像） | 原典未確認 | していない | — |
| ベイビィ・わるいバンギラス・ファイヤー ES2-005／QSG-055・怪電波マシーン・アンノーン・GD5-007／IP2-032 のウィンディ | 未対応（今回の範囲の外） | — | — |

## v0.164: クライアント向けの最小のアダプタ

- `kyuura_engine/client_api.py`: 別リポジトリの GUI 向けの JSON の境界（契約 `kyuura-client-api`・形式 1。ゲームの版・規約集合・記録の形式とは別の番号）。`ClientHub` が U7 の `ActionHost` を包み、信頼されたホストが `player(actor)`・`spectator()`・`host()` で入口を作る。要求で主体・閲覧者を変えられない。知らない種類・版・項目・型は決まったコードで拒否し、状態を変えない
- 応答と公開の更新を分けた。拒否は送り手だけ、受理のあとにだけ閲覧者（0・1・観戦者・ホスト）ごとに許された観測と状態の表示を送る。更新の番号は受理でだけ進み、秘密の値・エンジンの乱数を使わない。`operation_id` は対応づけだけ（重複の排除はない）
- U7-2 の修正: ホストの送信の結果を全員向けの知らせ（拒否では `None`）から、ホストだけへの定型の診断 `HostNotice` にした。初期配置の `supported` は eligible の選べるものだけで作った入力の範囲の保証と明示した（`supported_scope`）
- `examples/headless_client.py`: JSON の要求・応答だけで進める参照クライアント（番を終えるだけで山札がなくなって終局する）
- 新しいファイルは識別の設計の部品 `client_api`（層 `api_format`）。識別の方式の移行・3 つの規約集合の変更はない。エンジンの処理は変えていない
- 詳細: [client-api-v0.164.md](client-api-v0.164.md)

### v0.164 の配布の修正（版は 0.164.0 のまま）

- `pyproject.toml` の `packages = ["kyuura_engine"]` の固定の一覧では `kyuura_engine.resolution` が wheel・sdist に入らず、通常のインストールで `import kyuura_engine` が失敗した。`[tool.setuptools.packages.find]`（`kyuura_engine`・`kyuura_engine.*`。`namespaces = false`）で探し、sdist から `tests` を除く（`MANIFEST.in`）。`kyuura_engine` の中身・実装の識別は変えていない
- 配布物を名前で照らす `scripts/check_distribution.py`、インストール先の確かめ `scripts/smoke_installed_package.py`、回帰テスト `tests/test_distribution.py`
- 詳細と GUI が暫定の回避（`-e`）を外す手順: [installation.md](installation.md)

## v0.165: 合法手 API の番の基本の操作（U7-3）

- `legal_actions`: 自分の番の MAIN で、手札からベンチに出す（`play_basic`）・手札からエネルギーをつける（`attach_energy`）・手札から進化させる（`evolve`）・にげる（`retreat`）の候補を、番を終える候補に続けて出す。入力は段ごと（エネルギー・進化はカード → 場のポケモンの組を `options_by_choice`、にげるは控え → トラッシュするエネルギーで、費用は出すエネルギーの個数 `total_units`）
- 選べるもの・組の確かめは `engine.py` のコマンドの処理の前半を関数にした `check_play_basic`・`check_attach_energy`・`check_evolve`・`check_retreat_declaration`・`check_retreat`（同じ順番・同じコード・同じ文。状態・乱数・ログを変えない）。ゲーム上できない選べるもの・組は出さず、未裁定・未対応は実行できない区分で示す
- `supported` は受理のあとの反応・決定・停止のもとが場にないことを公開の情報で確かめた場合だけ（ほかは `may_stop_later`。自分のうらのカードの進化・にげるは `unverified`）
- `client_api` は同じ要求の形のまま扱う（契約 `kyuura-client-api`・形式 1、`kyuura_legal_actions_format` 1）。応答の形の追加だけ
- 停止の台帳（`docs/stop-policy-classification.json`）はエンジンの行番号だけが変わった。診断のコード表の生成の動的な呼び出し箇所を `check_evolve` に直した（コード表は同じ）
- 詳細: [legal-actions-u7-3.md](legal-actions-u7-3.md)

## v0.166: 合法手 API のワザの候補と宣言の入力（U7-4）

- `legal_actions`: 自分の番の MAIN で、ワザの宣言（`use_attack`。既存の `UseAttack`）の候補を、番の基本の操作の候補に続けて出す。1 段目はバトル場のポケモンが今持つワザ（`effects.available_attacks`。今の姿・［へんしん］・「思い出させる」・［サイコリンク］・許可で使えるワザ）、2 段目は宣言といっしょに選ぶもの（`stadium_coin`・`attack_power`・`with_power`。0 個以上・選んだ順。組は `options_by_choice`）
- 宣言の確かめは `resolution/flow.py` の `_use_attack` の宣言の前の先読みより前の部分を、同じ順番・同じコード・同じ文のまま関数にした `check_use_attack`（状態・乱数・ログを変えない）。候補の作成・入力の検査はこれだけを呼び、`apply_command`・宣言の前の先読みは呼ばない。ゲーム上宣言できないワザ・組は出さず、未裁定・未対応は実行できない区分で示す
- ワザの候補は `may_stop_later`（`preflight_not_evaluated`・`continuation_not_evaluated`）。`supported` にしない。自分のうらのバトル場のポケモンのワザは `unverified`
- 対象・トラッシュするエネルギー・山札から選ぶカード・写すワザは受理のあとの既存の決定（`answer_decision`）。コインの結果を選ばせない
- `client_api` は同じ要求の形のまま扱う（契約 `kyuura-client-api`・形式 1、`kyuura_legal_actions_format` 1）。応答の形の追加だけ。番の候補は partial（7 種類が未対応）
- 停止の台帳（`docs/stop-policy-classification.json`）は `resolution/flow.py` の行番号だけが変わった
- GUI が固定するコミット: `9506d6305e90ec262fbe77740d9aa57f04b980b6`（版 0.166.0。Git の URL からの通常のインストールとスモークテストで確かめた。[legal-actions-u7-4.md](legal-actions-u7-4.md) 8 章）
- 詳細: [legal-actions-u7-4.md](legal-actions-u7-4.md)

## v0.167: 合法手 API の場のポケモン 1 匹を指す操作（U7-5a・U7-5b）

- `legal_actions`: 自分の番の MAIN で、`remove_disguise`（既存の `RemoveDisguise`）・`discard_from_play`（`DiscardFromPlay`）・`reveal_face_down`（`RevealFaceDown`）の候補を、ワザの候補に続けて出す。1 段の `choose_option`（自分の場のポケモンの番号）
- 受け付ける前の確かめは、`engine.py` の 3 つの処理の前半を、同じ順番・同じコード・同じ文のまま関数にした `check_remove_disguise`・`check_discard_from_play`・`check_reveal_face_down`（状態・乱数・ログを変えない。読むのは公開の値だけ）。処理は変えていない
- 処理可能性: `remove_disguise` は `may_stop_later`（MH1・TK1 は処理のあとの確かめ）、`discard_from_play` は U7-3 と同じ条件で `supported`、`reveal_face_down` は `may_stop_later`（おもてにした結果を予告しない）。本人のうらのカードをすてる選べるものは FD1 の停止として示し、送る前に断る（直接のコマンドはエンジンが拒否する。意図した差）
- うらのカードの本当のカードだけが違う双子で、実行前の候補・入力・件数・並び・制約・理由・不正な入力への応答が同じ
- U7-3 のにげるの候補が、バトル場のなにかの化石・ピッピ人形（PF2）と自分のうらのバトル場のポケモン（FD1）で、候補の取得ごと失敗していたのを直した（`legal_actions.py` だけ）
- 番の候補は partial（`play_trainer`・`use_power`・`use_stadium`・`check_face_up_deck` が未対応）。`scope_kinds` は `MAIN_KINDS` の順のまま。`client_api` は同じ要求の形（契約 `kyuura-client-api`・形式 1）
- 採用の記録 ADOPT-U7-5AB と仕様の訂正（CORR-1: 情報源が未確認の経路は入力を返さない、CORR-2: GUI のコミットと固定するエンジンを分ける）を [legal-actions-u7-5-design.md](legal-actions-u7-5-design.md) に記録した。錯乱ジムの情報漏れ F-1 は、トレーナー（U7-5c）の前の独立した修正の作業 T-F1（今回は直していない）
- 停止の台帳（`docs/stop-policy-classification.json`）は `engine.py` の行番号だけが変わった
- GUI が固定するコミット: `669f3cafbffdc3a13c05b5f76c96e5a6925fca06`（版 0.167.0。Git の URL からの通常のインストールとスモークテストで確かめた。[legal-actions-u7-5ab.md](legal-actions-u7-5ab.md) 8 章）
- 詳細: [legal-actions-u7-5ab.md](legal-actions-u7-5ab.md)

## v0.168: 錯乱ジムで相手がかわりに使えるかの判定からの情報漏れの修正（T-F1）

- 錯乱ジムの「うら」: 聞かずにトラッシュする（ログ `chaos_not_borrowable`）のは、公開の情報だけで使えないと決まるとき（カードの性質・トレーナーの使用の禁止）だけにした。ほかは、いつも相手に `ACCEPT_REQUEST` を出す。相手が使うための条件を満たせないのに「使う」と答えたら、答えを拒否する（状態・乱数・ログを変えない。拒否は答えた人にだけ返る）
- ナツメのサイキックコントロール: 選べるものを公開の情報だけで作り、使うための条件を満たせないカードを選んだ答えを拒否する（選べるものの数・`discard_trainer_use_none` が使う人の手札の中身で変わっていた。F-8）
- 新しい関数: `effects.borrow_public_unusable_reason`・`borrow_condition_stop`・`require_borrow_playable`。CH1・MG1・TL1 の止め方、使う前の確かめ・コイン・費用・効果の順は変えていない。続行規約・カード ID の分岐は加えていない
- 意図した差: 相手が使うための条件を満たせない場面で、決定が出て「使わない」と答える操作列になる（v0.167 までは聞かずにトラッシュ）。公開の情報だけで満たせないと分かる条件も同じ扱い（F-9。戻すには型ごとの監査が要る）。既存のテストの期待を 1 か所直した
- 停止の台帳（`docs/stop-policy-classification.json`）は `engine.py`・`effects.py` の行番号だけが変わった
- U7-5 の設計の F-1・F-8 を fixed、T-F1 を implemented にし、U7-5c の依存が満たされたことを記録した（U7-5c は未実装）
- 配布の確かめ: コミット `6e9d22098efd4c6e3c545f04dd6bbaae936a5dda`（版 0.168.0）を、クリーンな仮想環境に Git の URL から通常のインストールをして、リポジトリの外からスモークテストした（錯乱ジムの「使う」の拒否と「使わない」を含む。`behavior_digest` はソースの木と同じ）。配布物の中身の検査は required=62・problems=0
- 詳細: [chaos-gym-borrow-t-f1.md](chaos-gym-borrow-t-f1.md)

## v0.169: 合法手 API の手札のトレーナー（U7-5c）

- 新しい候補の種類 `play_trainer`: 本人の手札から既存の `PlayTrainer` を送る（1 段。入力は手札のトレーナーカード 1 枚）。対象・枚数・費用・検索・錯乱ジム・［ちえくらべ］・サイキックコントロールは受理のあとの既存の決定（`answer_decision`）
- `engine.check_play_trainer`: `_play_trainer` の手札から出す前の確かめを、同じ順番・同じコード・同じ文のまま関数にした（エンジンの動作は同じ）。`use_condition` が偽なら、カードごとの使うための条件だけを呼ばない
- カードごとの使うための条件: A・A-own と、場だけを試す 6 つ（`PLAYABLE_BOARD_TRIALS`。読む値をたどった）は候補の作成で呼ぶ。実際の山札から引いて試す 5 つ（`PLAYABLE_NOT_EVALUATED`）は呼ばず `unverified`（理由 `use_condition_not_evaluated`）
- トレーナーの候補は `supported` にしない（受理の前の先読み・受理のあとを評価していない）。番の候補は partial のまま（`use_power`・`use_stadium`・`check_face_up_deck` が未対応。R-1・R-2 が残る）
- U7-5 の設計の U7-5c を implemented にした（U7-5d 以降は未実装）。既存の U7 のテストの coverage の期待から `play_trainer` を外した（意図した差）
- T-F1 の検証記録の訂正（[chaos-gym-borrow-t-f1.md](chaos-gym-borrow-t-f1.md) 7 章。124 件は成功 123・失敗 1、期待を直したあとの 53 件の実行は失敗 3）
- 配布の確かめ: コミット `3fc95d9ea9134794eb0f6c546f58299a1693d520`（版 0.169.0）を、クリーンな仮想環境に Git の URL から通常のインストールをして、リポジトリの外から client_api の `play_trainer` でトレーナーを使うスモークテストをした（`behavior_digest` はソースの木と同じ）。配布物の中身の検査は required=62・problems=0
- 詳細: [legal-actions-u7-5c.md](legal-actions-u7-5c.md)

## v0.170: 合法手 API の場のスタジアム（U7-5d）

- 新しい候補の種類 `use_stadium`: 場のスタジアムの自分の番に使ってよい効果（既存の `UseStadium`）。番のプレイヤーが使う（スタジアムの持ち主でなくてよい）
- 候補は使ってよい効果の登録（`StadiumEffect.activated`。登録した 24 の型のうち 8）から作る。常時の効果だけのスタジアムには候補を作らない
- 選ばせるものの宣言 `StadiumEffect.energy_choice`（エンジンの挙動は変えない）: タマムシシティジム・ヤマブキシティジムは、自分の場のポケモンについているエネルギーカード 1 枚の 1 段の候補。ほかは入力のない候補
- `engine.check_use_stadium`: `_use_stadium` の使う前の確かめを、同じ順番・同じコード・同じ文のまま関数にした（エンジンの動作は同じ）。使える 8 の実装の確かめの閉包に、状態の複製・U7-5c の場の試行はない
- キョウの忍者ジムは持ち主の知識の下限（v0.146）のまま。保守的な NJ1 は緩めていない。配分だけを変えた双子で候補・入力・応答が同じ
- スタジアムの候補は `supported` にしない。番の候補は partial のまま（`use_power`・`check_face_up_deck` が未対応。R-1・R-2 が残る）
- U7-5 の設計の U7-5d を implemented にした（U7-5e 以降は未実装）。既存の U7 のテストの coverage の期待から `use_stadium` を外した（意図した差）
- GUI への引き継ぎは U7-5a〜U7-5d をまとめた（GUI は 0.166.0 を固定）
- 配布の確かめ: コミット `0885d664913bc8e57279ed9e44ac51cc97d5a6bf`（版 0.170.0）を、クリーンな仮想環境に Git の URL から通常のインストールをして、リポジトリの外から client_api の `play_trainer` と `use_stadium` を使うスモークテストをした（`behavior_digest` はソースの木と同じ）。配布物の中身の検査は required=62・problems=0
- 詳細: [legal-actions-u7-5d.md](legal-actions-u7-5d.md)

## v0.171: 合法手 API の宣言する特殊能力（U7-5e）

- 新しい候補の種類 `use_power`: 自分の場のポケモンの、使用を宣言する特殊能力（既存の `UsePokemonPower`）。特殊能力の位置ごとに 1 つ（「ばける」でのせたカード・写した特殊能力を含む）。反応・ワザといっしょに使う力・常にはたらく力は候補にしない
- 型ごとの入力の宣言 `effects.POWER_INPUT_STAGES`（D-U75-INPUT-DECL。エンジンの挙動は変えない）: 56 の型の段（入力なし 45・1 段 4・2 段 5・3 段 2）。宣言のない型は入力の形を推測しない
- 依存する段（D-U75-CHAINED）: 2 段目以降の選ぶものの番号は前のすべての段の選び方ごとに別（`after`・`upstream_stages`。形式 1 への追加）。ほかの上流の番号を混ぜた入力は拒否する
- `engine.check_use_pokemon_power`: `_use_pokemon_power` の宣言の前の確かめを、同じ順番・同じコード・同じ文のまま関数にした（エンジンの動作は同じ）
- 状態の複製の上で試す 7 の実装は、パッケージ全体の呼び出しを名前で解決した閉包で、山札・サイド・置いておくカード・乱数・うらのカードの集合を読まないとたどった（名前で解決できない呼び出しは残る）。F-4 は双子で、本当のカードによらない FD1 と確かめた。相手のうらのカードを指定する組は unverified（F-5）
- 特殊能力の候補は `supported` にしない。番の候補は partial のまま（`check_face_up_deck` が未対応。R-1・R-2・自分のうらのカードの特殊能力が残る）
- U7-5 の設計の U7-5e を implemented にした（U7-5f・U7-5g は未実装）。既存の U7 のテストの coverage の期待から `use_power` を外した（意図した差）
- U7-5d の文書の訂正: キョウの忍者ジムの seed 1・17 は双子ではなく、別の対戦による合法な到達例
- 配布の確かめ: コミット `74c8e1f8ca03d017d5c0a8a79e6fdaa33d25b7f8`（版 0.171.0）を、クリーンな仮想環境に Git の URL から通常のインストールをして、リポジトリの外から client_api の `use_power`（2 段）を使うスモークテストをした（`behavior_digest` はソースの木と同じ）。配布物の中身の検査は required=62・problems=0
- 詳細: [legal-actions-u7-5e.md](legal-actions-u7-5e.md)

## v0.172: 合法手 API の U7-5f・U7-5g

- 新しい候補の種類 `check_face_up_deck`（U7-5f）: 既存の `CheckFaceUpDeckCard` の表示だけの候補。番のプレイヤーの MAIN に、相手の山札の 2 枚目より下のおもての位置（`owner`・`position`。公開の `face_up_count` だけから決める）を `unresolved_ruling` で示し、送る前に `CANDIDATE_NOT_EXECUTABLE` で断る（入力の形の誤りは `CANDIDATE_INPUT_INVALID`）。番のプレイヤーの MAIN のほかには示さない（API の対応の範囲。D-U75-FACE-UP-ACTORS）
- coverage の残り（U7-5g-3。D-U7-COMPLETENESS）: API 全体で決まった残りの分類 `residual.classes`（R-2〜R-5）と、その応答に当てはまる残り `residual.present`（公開の状態から決まる `public`・本人の候補から決まる `actor`）。completeness は対応しない種類と `partial_residual`（scope_kinds の種類の `not_offered` の分類）から決める。R-2 が残るあいだ番のプレイヤーの MAIN は partial。相手の山札のおもてが 2 枚以上なら、番でないプレイヤー・決定の回答者の応答も partial（R-4）。`unverified_paths`・`display_only_kinds` を加えた
- カツラの 2 枚目（U7-5g-1。D-U75-ENERGY2-SCHEMA）: カツラの効果がはたらく番の attach_energy に任意の 3 段目 `energy2`。1・2 段目の組で引く `options_by_path`（`path_stages`）。選べるものは `check_attach_energy` に 3 枚の組を渡した確かめから。1 枚の入力は今までの意味のまま
- 本人のうらのカードの特殊能力（U7-5g-2。D-U75-FACE-DOWN-POWER）: 本人が知る本当のカードの印刷の宣言する特殊能力を、本人の候補にだけ示す（エンジンの確かめを呼ばない。おもてにしない）。0・1 段の型は unverified の入力、2 段以上・宣言のない型・登録のない力は入力を返さない（R-3）
- R-2（自分のうらのバトル場のポケモンのワザといっしょに選ぶもの）は未対応のまま（D-U75-R2）
- U7-5 の設計の U7-5f・U7-5g を implemented にした。GUI の比べる相手を main の `088822c`（エンジン `74c8e1f`・0.171.0 を固定）に直した。既存の U7 のテストの coverage の期待から `check_face_up_deck` を外した（意図した差）
- 配布の確かめ: コミット `e26df79cc6dec913c1d15b5d8203df066334d65d`（版 0.172.0）を、クリーンな仮想環境に Git の URL から通常のインストールをして、リポジトリの外から client_api のカツラの 2 枚目・本人のうらのカードの特殊能力・`check_face_up_deck` を使うスモークテストをした（`behavior_digest` はソースの木と同じ）。配布物の中身の検査は required=62・problems=0
- 詳細: [legal-actions-u7-5fg.md](legal-actions-u7-5fg.md)

## U7 の総合検証の計画（v0.172 のあと。計画だけ）

- エンジン `e26df79`（0.172.0）・GUI `b1037bc`・renderer `af88231` の組の総合検証の計画を作った。テスト・ビルド・総合検証は実行していない。エンジンのコードと版は変えていない
- 詳細: [u7-integration-verification-plan.md](u7-integration-verification-plan.md)

## 検証用 AI の仕様と実装計画（v0.172 のあと。設計だけ）

- U7（エンジン `e26df79`・0.172.0）を通して対戦を進める検証用 AI の仕様と段階的な実装計画を作った。実装・テスト・対戦の実行はしていない。エンジンのコードと版は変えていない
- 詳細: [verification-ai-design.md](verification-ai-design.md)・[verification-ai-implementation-plan.md](history/verification-ai-implementation-plan.md)

## 検証用 AI の V0（v0.172 のあと。エンジンは変えていない）

- `tools/verification_ai`（配布物の外）: `client_api` の入口だけで固定条件の 1 対戦を進め、上限つきで終わり、操作・診断・終わり方を記録する。完全な記録の `replay_run` と、方策の seed による意味の列の再現を確かめる
- CN-1（`ActionHost` が `ReplayCollector`・`ViewHost` を包めない）を再現し、道具の側の包みで接続した（エンジンの側の扱いは未判断）
- 固定条件の 1 対戦（`hitmonchan-dewgong` 対 `venusaur-parasect`・既定の規約集合・seed 1）: `game_over`・受理 130・番 46・`replay_run` は `succeeded`・意味の列 142 行が一致。届かなかった種類・入力の形は文書の 7.3 節
- V1 以降（分布の拡張・ルールの方策・混合・`boundary`・`negative`・双子・広い対象・最小化）は未実装
- 詳細: [verification-ai-v0.md](verification-ai-v0.md)

## 検証用 AI の V1（v0.172 のあと。エンジンは変えていない）

- `tools/verification_ai` に分布 `uniform-candidate+uniform-tuple`（候補の中の完成した入力の組を上限 4,096 で列挙。上限を超えたら段ごとの方式に戻して記録）と、選択の過程・到達範囲の計測（取得ごと・状態ごと・試みごとを分ける）を加えた。段ごとの方式（V0）の選び方は変えていない
- 判断の整理（承認済み・暫定・保留・今回扱わない）と、CN-1 のエンジンの側の独立の課題（説明を直す案・failure の口を揃える案）を記録した
- 保存済みの V0 の実行を別のプロセスで 1 局再現し、意味の列 142 行・終わり方・完全な記録の行・`replay_run` が一致した
- 固定デッキ・既定の規約集合で 2 方式 × seed 11・12・13 の 6 局: seed 12・13 の 4 局が `game_over`、seed 11 の 2 局が開始の時点の既知の停止（`UNRESOLVED_MULLIGAN_COMPENSATION`）。どれも `replay_run` は `succeeded`・記録の対応の問題 0。`use_power`（3 段）に届いた。`options_by_path` などは届いていない
- V2 以降（ルール・混合の方策・`boundary`・`negative`・双子・広い対象・最小化）は未実装
- 詳細: [verification-ai-v1.md](verification-ai-v1.md)

## 検証用 AI の V2（v0.172 のあと。エンジンは変えていない）

- `tools/verification_ai` に、操作の種類だけで順位をつける rules-v1（ベンチ → 進化 → エネルギー → ワザ → ほかの送信できる操作 → 番を終える。同順位は方策の乱数で均等。入力は uniform-stage）と、選択のエピソードごとに混合の乱数で 1 回だけ方式を決める混合の方策を加えた。ランダム・ルール・混合は同じ行動生成・check・submit・記録・計測を使う
- 固定デッキ・既定の規約集合・seed 11・12・13 で rules・mixed（ε 0.25）の 6 局を実行し、V1 の uniform-stage の 3 局を再利用して比べた（再利用の根拠は、V2 のコードでの seed 12 の再現が V1 の記録と一致したこと）。seed 11 は 3 方式とも開始の時点の既知の停止。rules の seed 13 はエナジートランスの繰り返しで受理の上限（1,000）に届いた（方策による繰り返し。エンジンの拒否・停止はない）。どの局も `replay_run` は `succeeded`・記録の対応の問題 0。きぜつは未計測
- V3 以降（`boundary`・`negative`・双子・広い対象・最小化）は未実装
- 詳細: [verification-ai-v2.md](verification-ai-v2.md)

## 検証用 AI の V2 の補完（反復の抑制。v0.172 のあと。エンジンは変えていない）

- rules-v2（`RulePolicy(version=2)`）: 同じ番・同じ主体で同じ意味の操作（主体・種類・対象・入力の意味）が 2 回受理されたら、送る前の評価で抑え、同じエピソードで 2 回抑えた候補を end_turn より後ろへ下げる。候補・処理可能性は書き換えない（戦略上の選好）。mixed はルールの側の版を指定でき、ランダムの側は抑えないが受理を履歴に入れる。rules-v1・uniform-stage・uniform-tuple・mixed（rules-v1）の意味の列は変えていない
- seed 13（固定デッキ・既定の規約集合）: rules-v2・mixed（rules-v2・ε 0.25）とも `game_over`。同じ番の同じ操作の受理の最大は 2（V2 の rules-v1 は 168 で受理の上限）。`replay_run` は `succeeded`。mixed の別のプロセスでの再現は 290 行が一致
- V3 以降は未実装
- 詳細: [verification-ai-v2-repeat.md](verification-ai-v2-repeat.md)

## 検証用 AI の V3 の仕様と計画（v0.172 のあと。設計だけ）

- deep・boundary・negative を分けた V3 の仕様、D-6 の異常の判定の基準の案（判定の区分と、check・submit・受理のあとの表）、negative の変異と副作用の確かめ、最初の単位（固定デッキの通常の進行の中の negative）と段階の計画を作った。実装・テスト・対戦の実行はしていない。採用待ち
- 詳細: [verification-ai-v3-design.md](history/verification-ai-v3-design.md)

## 検証用 AI の V3-1（通常の進行の中の negative。v0.172 のあと。エンジンは変えていない）

- `tools/verification_ai` に、1 条件だけを変える変異（`negative.py`）・判定（`judge.py`）・実行の入口（`run_v3.py`）を加えた。候補を取得せず、方策と別の乱数で、check が valid のあと送る前に変異を試し、同じ取っ手の元の入力の check で復帰を確かめ、古い取っ手は受理のあとに試す。副作用の疑いで止める
- 固定デッキ・既定の規約集合・uniform-stage・seed 12・13 の 2 局: 変異の要求 96（check 48・submit 48）と復帰の check 24 がすべて期待どおり（`suspect` 0・`undetermined` 0）。通常の進行の意味の列・完全な記録の行・終わり方は V1 の記録と一致、`replay_run` は `succeeded`。`duplicate` は未到達
- V3-2 以降（boundary・構築した盤面・探索・R-B）は未実装
- 詳細: [verification-ai-v3-1.md](verification-ai-v3-1.md)

## 検証用 AI の V3-2（カツラの固定の到達例。v0.172 のあと。エンジンは変えていない）

- 固定の到達例（`tests/test_legal_actions_u7_5g_energy2.py` の `BLAINE_DECK`・seed 1 を出典と sha256 つきで道具に写した。固定デッキではない）を、公開の API の候補・入力・check・submit で進め、エネルギーを 1 枚・2 枚つけた（別々の対戦）。`options_by_path` の実際の応答（鍵・参照・使えない選ぶもの）と、受理のあとの観測・完全な記録での付与（1 枚・2 枚）を確かめた。`replay_run` は `succeeded`
- 変異: `unknown_option`・`wrong_actor`・`stale_after_accept` はすべて期待どおり（`suspect` 0）。`options_by_path` の単一の条件の別の経路と個数を保った重複は、この条件に前提を満たす例がなく未到達。経路で引く段の `count_over` は道具が対応していない
- BoundaryPolicy（候補の区分 → 候補の均等。範囲に unverified を加える）を加えたが、この条件の 40 操作では `unverified` は示されなかった。判定の規則 2（停止系の拒否はコード表の元のコードと経路の理由がそろうときだけ known_stop）
- 集計の書き出しの失敗（道具の誤り）は、対戦をやり直さず保存したファイルから集計を作った。V3-3 以降は未実装
- 詳細: [verification-ai-v3-2.md](verification-ai-v3-2.md)

## 検証用 AI の V3-3（構築盤面の代表例）と V3-2 の補完（v0.172 のあと。エンジンは変えていない）

- V3-2 の補完: 変異の結果を `run`・`not_applicable`・`unsupported_contract`（生成器の未対応）・`not_run` に分けた。判定の規則 3（停止系の拒否・受理のあとの停止を known_stop にするには、コード表のコード・分類・経路の理由に加えて代表の条件の根拠の登録と場面の宣言が要る。根拠がなければ undetermined）。受理と拒否で副作用の判定を分けた。V3-2 の文書に件数・分類の訂正を追記した
- V3-3: 既存のテストの盤面から作った fixture 4 つ（出典・sha256・変更・整合を記録。new_game から届いた証拠とは扱わない）を開始のスナップショットから復元し、公開の API だけで 4 ケースを実行した: `unverified` の受理（C1）、`unverified` のエンジンの拒否（C2。副作用なし・本当のカードを公開しない）、受理のあとの決定の答えでの既知の停止 DU1（C3。known_stop）、表示だけの FU2 への不正な要求（C4。CANDIDATE_NOT_EXECUTABLE）。どれも期待どおり、`suspect` 0・`undetermined` 0。C3 は同じスナップショットからの復元と新しい取っ手で同じ結果
- 構築盤面から始めた実行の完全な再現用記録・`replay_run` は対象の外。V3-4 以降は未実装
- 詳細: [verification-ai-v3-3.md](verification-ai-v3-3.md)

## v0.173: CN-1（ClientHub・ActionHost が包む対戦の failure の接続）と残件の一覧

- `ReplayCollector`・`ViewHost` に `failure` を加えた（包んだ `HostedGame` の値をそのまま返す。別の失敗の状態を持たない）。対応する包み: `HostedGame`・`ReplayCollector`・`ViewHost`（完全な記録あり・なし）・`RestoredGame`。版は 0.173.0（`behavior_digest` が変わったので、0.172.0 の記録・スナップショットは 0.173.0 では再実行・復元できない。既存の設計のまま）
- 確かめ: 回帰テスト `tests/test_client_api_cn1_v0_173.py` と関連のモジュール、配布物の照らし（required=62・problems=0）、コミット `ca36ba83e30b2bc8efb51180d9387578615f5a9b` の Git の URL からの通常のインストールとリポジトリの外の接続のスモーク
- 検証用 AI の V0〜V3-3 と U7 の残件の一覧と、次に進める 3 件の提案（実装は始めていない）
- 詳細: [cn1-failure-v0.173.md](cn1-failure-v0.173.md)・[verification-ai-inventory.md](history/verification-ai-inventory.md)

## v0.173 のあと: R-5（入力を返さない候補）の監査（文書だけ。エンジンの版は 0.173.0 のまま）

- R-5 の 8 経路の分類（A: 見えないカードの実行時の確かめ・B: 自分のうらのバトル場のにげる・C: この版が続けられない状態・今の登録では生成されない保守の守り 3 つ）と、最初の補完の計画（うらのバトル場のにげるの入力。実装は採用待ち）。準備の停止の規約集合ごとの既存の扱い。残件の一覧の分類を訂正した
- 静的な監査（コード・テスト・保存した証跡の読みだけ）。テスト・対戦は実行していない
- 詳細: [legal-actions-r5-audit.md](history/legal-actions-r5-audit.md)

## v0.174: R-5 の P6（本人のうらのバトル場のポケモンのにげるの入力）

- `legal_actions._retreat_candidate` のうらの分岐: 入力の公開を confirmed にし、控え・ついているカード（0〜枚数）の 2 段を返す。処理可能性は unverified のまま。にげるエネルギー・個数・タイプを読まず、`total_units`・`units` を省いて段 2 の `cost_evaluation`（not_evaluated）で示す。check は形だけ、submit は既存の `Retreat`。版は 0.174.0（`behavior_digest` が変わった）
- 確かめ: 新しいテスト `tests/test_legal_actions_p6_face_down_retreat_v0_174.py`（構築盤面: 契約・形の検査・双子・U7 と client_api と直接のコマンドの一致の 3 場面）と関連のモジュール、配布物の照らし（required=62・problems=0）、コミット `f7bf450580bf0d02573b4d032271be6b8e12d699` の Git の URL からの通常のインストールのスモーク
- R-5 の全体は解消していない（P2・P3〜P5・保守の守りが残る）。GUI・検証用 AI の追従は未着手。new_game からの到達は確かめていない
- 詳細: [legal-actions-p6-face-down-retreat.md](legal-actions-p6-face-down-retreat.md)

## v0.174 のあと: 検証用 AI の P6 への追従（エンジンの版は 0.174.0 のまま）

- 行動生成が段の `cost_evaluation` を厳密に確かめ、選ぶ数・重なりなし・選んだ順だけで選ぶ（uniform-stage・uniform-tuple。費用・個数を求めない）。判定の規則 4（P6 の拒否を元のコードで分け、受理の中身を分ける）
- 確かめ: `tests/test_verification_ai_p6.py` と既存の検証用 AI のテスト、構築盤面 3 つの固定確認（`tools.verification_ai.run_p6`。受理・エネルギー不足の拒否・トラッシュと受理のあとの決定。suspect 0）。new_game からの到達ではない
- GUI の追従は未着手
- 詳細: [verification-ai-p6.md](verification-ai-p6.md)

## v0.174 のあと: R-3（本人のうらのカードの特殊能力のうち、入力を返さない型）の監査（文書だけ。エンジンの版は 0.174.0 のまま）

- 今の条件をコードから整理し、型ごとに分類した（A: 2〜3 段の 7 つの型。うちたねはロケット団のヒトカゲの［ほのおをもらう］だけ。B: 1 段で選べるものが 0。E: 登録のない力・宣言のない型など、今の登録では生成されない）。最初の補完 U-R3a（2〜3 段の構造の組を `unverified` で示す）の計画。採用待ち・未実装
- 静的な監査（コード・テスト・文書の読みと、`effects.py` の構文の読み）。テスト・対戦は実行していない
- 詳細: [legal-actions-r3-audit.md](legal-actions-r3-audit.md)

## v0.175: R-3 の U-R3a（本人のうらのカードの、宣言の段が 2〜3 段の特殊能力の構造の入力）

- `legal_actions._face_down_power_candidates` の 2〜3 段の分岐: どの段も公開の値・本人の手札で作れる宣言の、構造の組（受け付けるかで絞らない）を、U7-5e と同じ `options_by_choice`・`after` で返す。入力の公開は confirmed、処理可能性は unverified。エンジンの確かめを呼ばない・おもてにしない。check・submit・エンジンの処理は変えていない。版は 0.175.0（`behavior_digest` が変わった）
- 確かめ: 新しいテスト `tests/test_legal_actions_u_r3a_v0_175.py`（構築盤面: 受理・`WRONG_ENERGY_TYPE` の拒否・トラッシュの U7 と client_api と直接のコマンドの一致、形の検査、相手の秘密だけの双子、公開されたカード id）と関連のモジュール、配布物の照らし（required=62・problems=0）、コミット `81e9e99f76c2a2071fbbc50f852d6c28a026d080` の Git の URL からの通常のインストールのスモーク
- R-3 の全体は解消していない（組が完成しない場面・今の登録では生成されない経路が残る）。GUI・検証用 AI の追従は未着手。new_game からの到達は確かめていない
- 詳細: [legal-actions-u-r3a-v0.175.md](legal-actions-u-r3a-v0.175.md)

## v0.175 のあと: 検証用 AI の U-R3a への追従（エンジンの版は 0.175.0 のまま）

- 行動生成・方策は既存のまま（依存する段の扱いで 2〜3 段を作れる）。判定の規則 5（うらのカードの特殊能力の拒否を、元のコードと条件に要る段で分け、受理の中身を公開のログで分ける）
- 確かめ: `tests/test_verification_ai_u_r3a.py` と既存の検証用 AI のテスト、構築盤面 3 つの固定確認（`tools.verification_ai.run_u_r3a`。受理・`WRONG_ENERGY_TYPE` の拒否と無副作用・3 段のトラッシュ。suspect 0）。new_game からの到達ではない
- GUI の追従は未着手
- 詳細: [verification-ai-u-r3a.md](verification-ai-u-r3a.md)

## v0.175 のあと: PT-5e（山札から引いて試すトレーナー）の監査（文書だけ。エンジンの版は 0.175.0 のまま）

- `PLAYABLE_NOT_EVALUATED` の 5 つの型・6 枚（`PMCG6-082`・`GD5-016`・`GD5-017`・`neo4-105`・`neo1-080`・`PR1-027`）の使うための条件を、呼び出しの閉包までたどった。結果は本人の手札・公開の枚数・おもての山札の不変条件だけで決まる（A）。受理の前の先読みは D、受理のあとは C
- 最初の補完案（6 枚の条件を候補で呼ぶ。版 0.176.0）と、現状維持の根拠、候補の入口の双子の計画。採用待ち・未実装
- 静的な監査（コード・テスト・文書の読み）。モジュールの読み込み・テスト・対戦は実行していない
- 詳細: [legal-actions-pt5e-audit.md](legal-actions-pt5e-audit.md)

## v0.176: PT-5e（山札から引いて試すトレーナー 6 枚の使うための条件を候補で呼ぶ）

- `legal_actions`: 5 つの型（6 枚）を `PLAYABLE_FACE_UP_PREFIX_TRIALS` にし、おもての山札の並びの不変条件が成り立つ状態で、実行時と同じ `check_play_trainer` を候補の作成で呼ぶ。通れば `may_stop_later`（受理・完走は保証しない）、ゲーム上使えなければ選べるものに出さない、未裁定・未対応は実行できない区分。崩れた状態は `unverified` のまま。`PLAYABLE_NOT_EVALUATED` は空。エンジンのゲームの処理・裁定は変えていない。版は 0.176.0（`behavior_digest` が変わった）
- 確かめ: 新しいテスト `tests/test_legal_actions_pt5e_v0_176.py`（前提 A・B、双子 42 組、対照、3 経路の一致）と関連のモジュール、配布物の照らし（required=62・problems=0）、コミット `6f627007a2a7101be066ac6ba035e838a75e36e1` の Git の URL からの通常のインストールのスモーク
- 残る: 受理の前の先読みの読む値、構築盤面の入口の不変条件（独立した課題）、new_game からの到達、GUI・検証用 AI の追従（AI の `v2_repeat` の GOLDEN は保証の文の変更で変わる）
- 詳細: [legal-actions-pt5e-audit.md](legal-actions-pt5e-audit.md) 9 章

## v0.176 のあと: 検証用 AI の 0.176.0 への追従（AI の側だけ。エンジンの版は 0.176.0 のまま）

- `tools/verification_ai/records.py`: 行動の列（`action_sequence`・形式 `action-meaning/v2`）と API の契約の値の列（`contract_sequence`・形式 `candidate-contract/v1`）を分け、形式の名前つきの指紋（`sequence_digest`）にした。旧形式 `meaning_sequence`（`meaning/v1`）は保存済みの証跡のために変えていない
- `v2_repeat` の 4 件の失敗の原因: 旧形式の指紋が候補の保証の文をふくみ、`play_trainer` の `guarantees.preconditions` の文の変更だけで変わった（0.175.0 と 0.176.0 の小さな対戦 6 つで、違う葉はこの文だけ。行動の列は同じ）
- PT-5e: 通る 6 枚は deep の既存の条件で選ぶ対象に入る。使えないものは出ない、実行できない区分は選ばない、崩れた状態の `unverified` は deep で選ばない。判定・方策・入力生成・乱数・反復の抑制は変えていない
- 確かめ: 関連する AI のモジュール 10 個を 1 つずつ別のプロセスで実行し、失敗 0。パッケージの版・`behavior_digest` は前後で同じ
- 残る: GUI の追従、通常の対戦で 6 枚が選ばれる場面、受理の前の先読み（D）、`ClientHub.from_state` の入口の不変条件
- 詳細: [verification-ai-v0176-follow.md](verification-ai-v0176-follow.md)

## v0.176 のあと: PT5E-FROM-STATE-INVARIANT の監査と最小修正の計画（文書だけ。エンジンの版は 0.176.0 のまま）

- `ClientHub.from_state`・`ActionHost.from_state` は渡した状態を複製するが `check_invariants` を確かめない（確かめるのは `new_game`・`apply_command` の返す状態と、スナップショットの保存・復元だけ）。テスト専用の改変で崩した状態では、送信の結果が秘密の位置で分かれる（通常の対戦・スナップショットからは届かない）
- 推奨: 2 つの `from_state` の共通の下位の関数で、複製を `check_invariants` で確かめ、ホスト・取っ手を作る前に固定の文の例外で拒否する。信頼された内部の組み立て（`HostedGame(state)` など）は変えず契約を明記、無検査の選択肢は加えない、PT-5e の候補の側のガードは残す
- 採用の判断・実装・テストは未着手（このときの記録。v0.177 で実装した。次の節）
- 詳細: [pt5e-from-state-invariant-audit.md](pt5e-from-state-invariant-audit.md)

## v0.177: PT5E-FROM-STATE-INVARIANT（from_state の共通の状態の確かめ）

- `adapter.checked_state_copy`（型 → 複製 → 複製の `check_invariants`）を `ClientHub.from_state`・`ActionHost.from_state` の両方が呼び、不整合な状態を hub・セッション・取っ手を作る前に `adapter.UnusableStateError`（`ValueError` の子。`code` `STATE_INTEGRITY`・`STATE_CHECK_ERROR`。文は固定。`problems` はホスト・検証者だけ）で拒否する。型の違いは `TypeError`。`MemoryError` は投げ直し、`KeyboardInterrupt`・`SystemExit` は捕まえない
- 変えていないもの: `HostedGame(state)`・`ActionHost(game)`・`ClientHub(game)`（信頼された内部。前提を契約に書いた）、PT-5e の候補の側のガード、`apply_command` の実行のあとの確かめ、JSON のスキーマ、規約集合・決定の再開先の確かめ（コマンドごとのまま）。無検査の選択肢は加えていない
- 確かめ: 新しいテスト `tests/test_from_state_integrity_v0_177.py`（12 件）と 29 モジュールの回帰（失敗 0。既存の盤面で拒否されたものはない。PT-5e の 2 件を契約の変更に合わせた）、配布物の照らし（required=62・problems=0）、コミット `01317a649e65461dfeffabfa0b4893840ae6d9ee` の Git の URL からの通常のインストールのスモーク
- 版は 0.177.0（`behavior_digest`・`instrumentation_digest` が変わった）。0.176.0 の記録・スナップショットは 0.177.0 では再実行・復元できない（既存の設計）
- 残る: GUI の追従、不変条件が到達可能性より弱いこと、低層の API・内部の組み立てからの崩れた状態（契約で呼び出し側の責任）
- 詳細: [pt5e-from-state-invariant-audit.md](pt5e-from-state-invariant-audit.md) 9 章

## v0.177 のあと: UP-5t の静的な監査（文書だけ。エンジンの版は 0.177.0 のまま）

- 状態の複製の上で試す特殊能力の 7 型（8 枚）の `check_usable` から、ソースの構文だけで呼び出しを追った（strict 201・broad 2,449 の関数。件数は網羅の証明ではない）
- 6 型と、相手の対戦ポケモンがうらでない `CoinConditionOnEitherActive` は、公開の値・本人の手札だけを読み、試行は複製の上だけ（A）
- 相手の対戦ポケモンがうらのカード（マチスの秘策）のとき、［くさいかふん］・［えんかくさいみん］の候補の試行が本当のカードを読み、候補の側にはエンジンの `_identity_independent` に当たる保護がない（C。応答が実際に変わるかは未確認）
- 次の最小の作業の案（UP-5t-C1。候補の側で相手のうらのカードの本当のカードを読んだら `unverified`）と双子の計画を記した。実装・テストは未着手
- 詳細: [legal-actions-up5t-audit.md](legal-actions-up5t-audit.md)

## v0.178: UP-5t-C1（特殊能力の候補の確かめが、相手のうらのカードの本当のカードを使ったら使わない）

- `legal_actions._power_verdict`: `check_use_pokemon_power` を新しい空の `zones.IDENTITY_CONSULTED` のもとで呼び（外側の値を `finally` で戻す）、相手のうらのカードを使ったら、受け付ける・拒否・停止のどれでも結果を使わず `unverified`（`face_down_reveal_not_evaluated`）。ほかの例外は投げ直す。エンジンの処理・裁定・`_identity_independent` は変えていない
- 対象の経路: ［くさいかふん］（PMCG4-006）・［えんかくさいみん］（PMCG4-033）の試行が、相手のうらの対戦ポケモンをおもてにして「たねポケモン」かを見る（UP-5t の監査の C）。修正の前の構築盤面では外へ出る差は出なかったが、本当のカードの読みは実行で確かめた
- 確かめ: 新しいテスト `tests/test_legal_actions_up5t_c1_v0_178.py`（11 件。双子・対照・記録の扱い・3 経路）と関連のモジュール。検証用 AI の `v2_repeat` は契約の値の指紋 2 つが保証の文の変更で変わる（AI の追従で更新）。配布物の照らし（required=62・problems=0）、コミット `8f5329d6fb9eeeb783f3d6f57128069ffc0d98a0` の Git の URL からの通常のインストールのスモーク
- 版は 0.178.0（`behavior_digest` が変わった）。0.177.0 の記録・スナップショットは 0.178.0 では再実行・復元できない（既存の設計）
- 残る: UP-5t の D（静的な監査だけ）、GUI・AI の追従
- 詳細: [legal-actions-up5t-audit.md](legal-actions-up5t-audit.md) 11 章

## v0.178 のあと: 検証用 AI の 0.178.0 への追従（AI の側だけ。エンジンの版は 0.178.0 のまま）

- `v2_repeat` の 2 件の失敗（rules-v1-s13・mixed-v1-s13 の `candidate-contract/v1`）の原因: use_power の行の `candidate.guarantees.preconditions` だけが違う（保証の文に加わった 1 文）。行動の列・trace のほかの値は同じ。`CONTRACT_GOLDEN_0178` を加えて 2 つだけを来歴つきで更新した
- 範囲: ガードが働く候補（相手のバトル場がうら）は `unverified` で、deep の通常の範囲から除く（ほかの候補があるので代替は起きない。範囲が空のときだけ既存の代替）。boundary には入る。おもての対照は `may_stop_later`。判定・方策・入力生成・反復の抑制は変えていない
- 確かめ: 新しいテスト `tests/test_verification_ai_v0178_follow.py`（9 件）と関連する AI のモジュール 5 個を、1 つずつ別のプロセスで実行した。パッケージの版・実装の識別は前後で同じ
- 残る: GUI の追従（固定するのは `8f5329d6fb9eeeb783f3d6f57128069ffc0d98a0`）、UP-5t の D、トレーナーの候補への拡張
- 詳細: [verification-ai-v0178-follow.md](verification-ai-v0178-follow.md)

## v0.178 のあと: UP-5t の D とトレーナーの候補の情報境界の静的な監査（文書だけ。エンジンの版は 0.178.0 のまま）

- 型注釈から受け手を推論する走査（ソースの構文だけ。`kyuura_engine` を import しない）で、UP-5t の D（名前で解決した状態のメソッド 129 か所・多態 34 か所）を絞った。129 か所と多態の 31 か所は型で解決し、本当のカードを読む関数に届く 7 型は `CoinConditionOnEitherActive`（v0.178 で対処済み）だけ。残る D は型注釈・登録・スレッドの前提
- 以前の broad の閉包（2,449）は上限ではなかった（基底のメソッドの中の `self.m` が下の型の上書きに届く 69 の関数を含まない。どれも登録の文面の照らし）
- トレーナーの 77 の `check_playable` のうち、相手のうらのカードの本当のカードを読むのは、ねむれ!ねむれ!（PMCG4-054）・トロピカルウインド（PR1-074）の試行（相手のバトル場がうらのとき）だけ。判定が本当のカードによりうるが、候補の側に保護がない（C。外へ出る差は未再現）。U7-5c 4.2 節の記録を CORR-4 で訂正した
- 次の最小の作業の案（PT-5t-C1。UP-5t-C1 と同じ記録の方式をトレーナーの候補に付け、使ったら `unverified`）と双子の計画を記した。公開の情報で事前に区別する案と比べた。実装・テストは未着手
- 詳細: [legal-actions-up5t-d-trainer-audit.md](legal-actions-up5t-d-trainer-audit.md)

## v0.179: PT-5t-C1（トレーナーの候補の確かめが、相手のうらのカードの本当のカードを使ったら使わない）

- `legal_actions._trainer_candidate`: `check_play_trainer` を UP-5t-C1 と同じ記録（`zones.IDENTITY_CONSULTED`。呼び出しのあいだだけ新しい空の並び、`finally` で戻す）のもとで呼び、相手のうらのカードを使ったら、受け付ける・拒否・停止のどれでも結果を使わず、その選べるものを `unverified`（`face_down_reveal_not_evaluated`）にする（拒否でも外さない）。記録の本体を `_probe_recording_identity` に移した（特殊能力の側の振る舞いは同じ）。submit・効果の処理・裁定は変えていない
- 対象の経路: ねむれ!ねむれ!（PMCG4-054）・トロピカルウインド（PR1-074）の試行が、相手のうらのバトル場をおもてにして「たねポケモン」かを見る（監査の 4.3 節の C）。修正の前の構築盤面（2 型 × 本当のカード 3 種）では外へ出る差は出なかったが、本当のカードの読みは実行で確かめた
- 記録のあとの公開の拒否（リムーブ禁止ジム・MG1）も `unverified` に覆う（保守的。今の登録の 2 型では起こらない）。候補の側の評価を弱めただけで、エンジンの合法性は緩めていない
- 確かめ: 新しいテスト `tests/test_legal_actions_pt5t_c1_v0_179.py`（14 件。双子・対照・記録の扱い・3 経路）と関連の 8 モジュール、版のあとの `preset_decks_v0_20`・`distribution`。検証用 AI の `v2_repeat` は契約の値の指紋 4 つが保証の文の変更で変わる（行動の列は同じ。AI の追従で更新）。配布物の照らし（required=62・problems=0）、固定コミット `4b6e3fea9212c50622dcfea7142dcc76fd14b09d` の通常のインストールとスモーク
- 版は 0.179.0（`behavior_digest` が変わった）。0.178.0 の記録・スナップショットは 0.179.0 では再実行・復元できない（既存の設計）
- 残る: GUI・AI の追従、UP-5t の D（静的な前提）、監査の 4.5 節の 7 型の前提
- 詳細: [legal-actions-up5t-d-trainer-audit.md](legal-actions-up5t-d-trainer-audit.md) 12 章

## v0.179 のあと: 検証用 AI の 0.179.0 への追従（AI の側だけ。エンジンの版は 0.179.0 のまま）

- `v2_repeat` の 4 件の失敗（4 つの対戦の `candidate-contract/v1`）の原因: play_trainer の行の `candidate.guarantees.preconditions` だけが違う（保証の文に加わった 1 文）。行動の列・trace のほかの値・終わり方・反復の抑制の鍵は同じ。`CONTRACT_GOLDEN_0179` を加えて 4 つを更新し、0.178.0 の値は来歴として残した。行動の固定値は変えていない
- 範囲: play_trainer の候補の区分・選べるものの区分・完成入力の区分を分けて確かめた。同じ候補に may_stop_later と unverified の選べるものが混ざると、候補は deep の範囲に残り、deep は unverified の選べるものだけを選ばない。boundary・代替（deep の範囲が空のときだけ）は選べる。判定は変えていない（規則 5）
- 確かめ: 新しいテスト `tests/test_verification_ai_v0179_follow.py`（11 件）と、`v2_repeat`・`v0178_follow`・`v0176_follow`・`p6`・`u_r3a` を 1 つずつ別のプロセスで実行した。パッケージの版・実装の識別は前後で同じ
- 残る: GUI の追従（固定するのは `4b6e3fea9212c50622dcfea7142dcc76fd14b09d`）、UP-5t の D、おもての山札の位置を読むトレーナー 7 型の前提
- 詳細: [verification-ai-v0179-follow.md](verification-ai-v0179-follow.md)

## v0.179 のあと: 検証用 AI の上限つき逐次バッチ（AI の側だけ。エンジンの版は 0.179.0 のまま）

- `tools/verification_ai/batch.py`: 計画（既定値を展開・計画の sha256）、同じプロセスで 1 局ずつ、attempt ごとの確定保存（一時ファイル → `os.replace`・ハッシュの表・最後に `COMPLETE.json`）、照合つきの再開（未完了の attempt は残して別の attempt）、ロック（PID で自動解除しない）、追記だけの台帳（累積の時間）、全体の時間・局数・証跡の量の上限、停止方針（suspect・異常の候補・replay の不一致・例外系で止め、undetermined は数えて続ける）、保存済みの局からの集計。単局は既存の runner・方策・行動生成・replay_run をそのまま使い、judge は保存する trace に後から当てる
- runner: `MemoryError` を `exception` の終わり方に変えずに投げ直す（1 か所）。方策の順位・反復の抑制・乱数の消費は変えていない（計画の経路で `ACTION_GOLDEN` が同じ）
- 初回の 30 局（`hitmonchan-dewgong` vs `venusaur-parasect`・`CS-KYUURA-CURRENT@1`・seed 1001〜1010 × uniform-stage・rules-v2・mixed）: すべて `game_over`、送信 4126 件と終わり方 30 件の判定はすべて expected、異常の候補・拒否は 0、replay_run は 30 局とも期待どおり。7 局で正常に止めて再開し、完了局を再実行しないことを確かめた（累積 73 秒）
- 確かめ: `tests/test_verification_ai_batch.py`（27 件）と `v2_repeat`・`v0179_follow`・`v0` を 1 つずつ別のプロセスで実行した。パッケージの版・実装の識別は前後で同じ
- 残る: 停止のある局の known_stop の根拠（既存の残件）、大量の対戦の前の証跡の量と再開の照合の時間の判断
- 詳細: [verification-ai-batch.md](verification-ai-batch.md)

## v0.179 のあと: 逐次バッチの判定の補完と 99 局（AI の側だけ。エンジンの版は 0.179.0 のまま）

- 判定: runner が本人のうらのカードの特殊能力の受理のあとの公開のログを trace に記録し、単局の判定とバッチが同じ入口（`judge_recorded_face_down_power`・`judge_run_termination`）を使う。規則の版 5 のまま。受理の中身は送信の判定と別に数える
- 停止方針（計画の形式 2）: undetermined を理由で分類（根拠不足の停止・未知の診断・契約の未知・no_progress・その他）。根拠不足の停止だけ続け、ほかは止める。known_stop の登録は増やしていない
- 証跡の量: 管理・ゲーム（完了局）・未完了・派生に分け、集計を作り直してもゲームの証跡の量は変わらない
- 99 局（`hitmonchan-dewgong` vs `venusaur-parasect`・`CS-KYUURA-CURRENT@1`・seed 2001〜2033 × uniform-stage・rules-v2・mixed）: game_over 95・halted_known 3（`UNRESOLVED_MULLIGAN_COMPENSATION`。根拠不足の undetermined）・limit_accepted 1。送信 15654 件の判定はすべて expected、suspect・異常の候補・拒否は 0、replay_run は 99 局とも期待どおり。累積 280 秒・ゲームの証跡 514 MB
- 確かめ: `tests/test_verification_ai_batch_judge.py`（11 件。U-R3a の fixture を本物の runner からバッチの判定の入口まで）と、batch・v2_repeat・v0179_follow・u_r3a・v3_1・v3_3 を 1 つずつ別のプロセスで実行した。パッケージの版・実装の識別は前後で同じ
- 残る: 準備の停止の known_stop の根拠、P6 の受理の中身の判定の接続、局数を増やす前の証跡の量の判断
- 詳細: [verification-ai-batch.md](verification-ai-batch.md) 11 章〜15 章

## v0.179 のあと: P6 の受理の中身の判定の接続（AI の側だけ。エンジンの版は 0.179.0 のまま）

- 判定: runner が P6 の受理のあとの公開のログも trace に記録し、単局の判定とバッチが同じ入口（`judge_recorded_accepted_content`。P6 は既存の `judge_p6_accepted`）を使う。規則の版 5 のまま。U-R3a と P6 を分けて数える
- 停止方針（計画の形式 3）: 受理の中身の記録の欠けを undetermined の分類 `accepted_content_unrecorded`（初期値 stop）にし、根拠不足の停止と分けた
- 確かめ: `tests/test_verification_ai_p6_accepted.py`（8 件。既存の P6 の 3 つの構築盤面を本物の runner からバッチの判定の入口まで）と、関連する 8 モジュールを 1 つずつ別のプロセスで実行した。新しい対戦は実行していない。パッケージの版・実装の識別は前後で同じ
- 旧記録: 30 局・99 局の trace には P6 の受理の公開のログの記録がない（P6 の送信は両方とも 0 件）。旧バッチは新しい版で再開しない
- 詳細: [verification-ai-batch.md](verification-ai-batch.md) 16 章

## v0.179 のあと: 検証用 AI の次の小規模バッチの計画と実行（C1・C2）

- 推奨: 計画の形式 3 の 2 計画・合計 54 局・上限 10 分・1 GiB。C1 は固定デッキ第2版（新しいトレーナー・決定）、C2 は第1版の組の `CS-KYUURA-PLAY-S2A@1`（準備の停止の続行と、続行のない局の 99 局との一致）
- マチスの秘策・スタジアム・P6・U-R3a・unverified の選択は、バッチのデッキリストと boundary の方式の実装が要るので、追加案に分けた
- 詳細: [verification-ai-batch-plan3.md](verification-ai-batch-plan3.md)（採用の判断が要ること 8 章）
- 実行（C1・C2 を採用。2026-11-11）: 54 局すべて完了（C1 game_over 27、C2 game_over 26・limit_accepted 1）・replay_run 54 局とも成功・バッチの停止 0（送信の拒否 15・受理の上限による終わり 1 は別に数える）・suspect 0。C1 は第2版だけのトレーナー 5 種類の使用が受理され、決定の種類が 3 から 8 に増えた。エネルギー回収の 0 枚の選択の拒否 15（`UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE`。judge は根拠不足の undetermined）。C2 は比較条件 24 組が 99 局と行動の列で一致し、回帰条件 seed 2025 の 3 局は開始で `PC-SETUP-MULLIGAN-COUNT` を 1 回適用して最後まで進んだ。エンジン・方策・道具のコードは変えていない（比較の処理は証跡に保存）。詳細は同じ文書の 10 章
- 結果の確認（3 点。新しい対戦なし）: ER9 の拒否 15 件を記録で照合し、judge の規則 6（記録した API の値で条件を確かめたときだけ known_stop。TOOL_VERSION 4）を加えた。保存済みの 153 局への当て直しで変わったのは C1 の 15 行だけ。最小 0 の段・check・実行時の拒否の契約と同じ形の箇所を整理（API は変えていない）。`search_deck` などの情報の公開は、保存した範囲（本人の観測・試み）の全件で漏れなし（更新・ログ・観戦者の観測は未保存）。詳細は同じ文書の 11 章

## v0.179 のあと: 検証用 AI の主体別の観測・更新・公開ログの記録（AI の側だけ。エンジンの版は 0.179.0 のまま）

- 送信ごとに、プレイヤー 0・1・観戦者の送信前後の観測・その送信で新たに発生した更新・新たに公開されたログを、ローカルの通し番号・operation_id・受理番号と対応付けて残す（`tools/verification_ai/observe.py`。主体別の内容はエンジンの閲覧用記録、対応表は `observe/rows.jsonl`）。計画で有効にしたときだけ（計画の形式 4・TOOL_VERSION 5）。既存の `actors/<主体>.jsonl`・trace・完全な記録の意味は変えていない
- 記録側は更新を取り出さない（runner の通常の取り出しの写しだけ）。取り出されなかった更新・記録の失敗は欠けとして残す。記録の有効・無効で行動の列・乱数・最後の状態・通常の更新は同じ（fixture の 6 ケースと、既存の行動の指紋の設定）
- 限定確認: 検索の選べるものは回答者だけ、相手が答える決定の入力は答える主体だけ、ポケモン交換おじさんのカードは全員のログ、ER9 の拒否は本人だけ、P6・U-R3a の受理の公開ログは受理の中身の判定へ同じく渡る。関連の 8 モジュール 129 件が成功。新しい対戦バッチは実行していない。証跡量は 1 局あたり約 2.2 倍
- 詳細: [verification-ai-observation.md](verification-ai-observation.md)

## v0.179 のあと: 検証用 AI のバッチの明示的なデッキリストと方式 boundary（AI の側だけ。エンジンの版は 0.179.0 のまま）

- 計画で、側ごとに固定デッキか明示リスト（形式 `kyuura-vai-decklist/1`: 形式の版・ラベル・出典・[カード ID, 枚数] の並び・内容の確認値）のどちらか 1 つを指定できる（`tools/verification_ai/decklist.py`。厳密な検証。外部ファイルは計画を作るときに 1 回だけ読んで取り込む）。展開は項目の並びのまま（固定デッキと同じ規則）。`content_sha256` は並びに依らない内容、`sha256` は展開した並び（初期配列）の確認値。固定デッキの並び・確認値は変えていない
- 合法性はエンジンの `deck_problems` だけ。計画を作るとき・再開の照合・各局の開始の直前に当て、結果を記録し、不合格なら対戦を始めない
- 方式 `boundary` = 方策 boundary + プロファイル boundary（V3-2 の組）。定義した方策・プロファイル・分布の組だけを計画に書き、ほかは拒否する。deep の範囲・代替・順位・乱数の消費は変えていない
- 観測の記録の失敗・欠落: 要約の観測の状態の欠けでも止める。完了マーカーに `evidence`（停止つき・停止なし）。照合で停止の理由を要約から計算し直し、`observe/summary.json` と照らす。CLI は `--observation` か `--no-observation` の明示が必須
- 計画・完了の形式 5・TOOL_VERSION 6（形式 4 以前は再開しない）。関連の 10 モジュール 163 件が成功。新しい対戦バッチは実行していない
- 詳細: [verification-ai-decklist.md](verification-ai-decklist.md)
- 次の小規模バッチの計画 4（明示リスト `L67-U`・`LUCKY_DECK` 対 `CONNECT_DECK`、rules-v2 と boundary、観測の記録つき 12 局）: 2026-11-12 に実行し、12 局とも停止なしで完了。マチスの秘策・おもてにする・スタジアムの play_trainer と use_stadium は届き、P6・U-R3a・unverified の選択は届かなかった（11 章）。[verification-ai-batch-plan4.md](history/verification-ai-batch-plan4.md)（採用の判断が要ること 8 章）
- 到達目的の方策 `reach`（P6・U-R3a を目標に、秘策の決定・うらの控えの入れ替え先・おもてにする操作の選び方を変える。合法性はエンジンのまま。`real` を使わない）: 仕様と最大 4 局の計画だけ（2026-11-12。実装・テスト・対戦はしていない。採用の判断待ち）。[verification-ai-reach-policy.md](verification-ai-reach-policy.md)
- 到達目的の方策 `reach` 版 1 を実装（2026-11-12。方式 `reach-p6`・`reach-u-r3a`、計画・完了の形式 6・TOOL_VERSION 7、判定の規則 6 とエンジンは変えない）。目標の試行は両方の主体を合わせて 1 局 1 回で、submit を実際に呼んだ時点で達成とし、そのあと・保護の 3 番を使い切ったあとは rules-v2 と deep に戻る。関連の 16 モジュール 260 件が成功。fixture（構築盤面）で P6・U-R3a の送信まで確かめた。new_game からの 4 局は未実行。[verification-ai-reach-policy.md](verification-ai-reach-policy.md) 12 章
- 到達目的の方策 `reach` 版 1 の限定確認 `vai-batch-r1`（2026-11-13。L67-U 同士・seed 4101・4102・4 局・観測の記録つき。到達を狙った方策による new_game からの実行）: 4 局完了・停止なし。P6 は 2 局とも、U-R3a は 1 局で目標の操作を 1 回送って受理（受理の中身はどれも「たねでないのでトラッシュ」。「おもてにしてにげた」「おもてにして使った」は未出現）。[verification-ai-reach-policy.md](verification-ai-reach-policy.md) 13 章
- 到達目的の方策 `reach` の次の小規模確認 `vai-batch-r2`（P6 のおもてにしてにげる・U-R3a のロケット団のヒトカゲの使用）の仕様と計画（2026-11-13。設計だけ・未実装・未実行）: reach 版 2（P6 の対象をディグダ・ケーシィに限定・ヒトカゲの入力を炎エネルギーへ寄せる選好）と、明示リスト `L67-URC`・seed 4201・4202 の最大 4 局。r1 の結果の表現の限定（入力生成失敗 0 は目標の操作だけ・`UNSUPPORTED_SECRET_PLAN_LOST_TARGET` は undetermined）も記録。[verification-ai-reach-policy.md](verification-ai-reach-policy.md) 13.10 節・14 章
- 到達目的の方策 `reach` 版 2 を実装（2026-11-13。方式 `reach2-p6`・`reach2-u-r3a`、TOOL_VERSION 8、計画・完了の形式 6・判定の規則 6・エンジンは変えない。版 1 の選び方・乱数の消費は同じ）。関連の 9 モジュール 161 件が成功。構築盤面で「おもてにしてにげた」「おもてにして使った」の受理と `WRONG_ENERGY_TYPE` の正常な拒否を確かめた（new_game からの到達ではない）。`vai-batch-r2` の 4 局と L67-URC の合法性の確かめは未実行。[verification-ai-reach-policy.md](verification-ai-reach-policy.md) 15 章
- reach 版 2 の小規模確認 `vai-batch-r2`（2026-11-13。L67-URC 同士・seed 4201・4202・4 局・観測の記録つき。到達を狙った方策による new_game からの実行）: 4 局完了・停止なし。P6 は 1 局で「おもてにしてにげた」（`p6_revealed_and_retreated`）、U-R3a は 1 局で「おもてにして特殊能力を使った」（`face_down_power_revealed_and_used`）を受理。ほかの 2 局は秘策でうらのカードを出せず未到達。[verification-ai-reach-policy.md](verification-ai-reach-policy.md) 16 章
- 大量対戦へ向けた資源と実行予算の設計（2026-11-13。保存済みの 8 バッチ・コードの読み取りと集計だけ。実装・対戦なし）: 時間・メモリ（プロセスの累積ピーク）・証跡の量の整理、保持・再開の照合・上限の構造、次の 2 計画の下書き（通常の進行 30 局・観測なし、到達目的 12 局・観測あり。合計 900 秒・1792 MiB。現行の道具のまま実行でき、保存方式の変更は不要）。[verification-ai-scale-budget.md](verification-ai-scale-budget.md)
- 資源設計の推奨案の実行 `vai-batch-s1`・`vai-batch-s2`（2026-11-13。L67-URC 同士。A は rules-v2・boundary の 30 局・観測なし、B は reach2 の 12 局・観測あり。1 局ずつ実行し、局の間で容量を確認）: 42 局が完了し、停止・予算や容量による終了はなし。replay は期待どおりで、累積 237.5 秒・209.2 秒。B の目標の実送信は P6 4 局・U-R3a 1 局で、すべて受理。[verification-ai-scale-budget.md](verification-ai-scale-budget.md) 9 章
- `vai-batch-s1` の拒否 8・undetermined 2・再送回避 5 の保存済みの記録による確認（2026-11-13。調査・文書化だけ）: 拒否は 8 件ともエンジンの rejected で、契約・裁定・judge と一致 5・judge の根拠が未登録 3（undetermined 2 を含む）。判定の不一致・情報漏れらしいものは 0。契約の文面の不一致 1（うらのバトル場のワザの候補の guarantees）。[verification-ai-batch-s1-rejection-audit.md](history/verification-ai-batch-s1-rejection-audit.md)

## v0.180: S1 監査の F-1（うらのバトル場のワザの候補の保証の文を実装に合わせる）

- `legal_actions.GUARANTEE_FACE_DOWN_ATTACK` を新しく作り、`_attack_candidate` でバトル場がうら（公開）のときだけ付ける。0.179.0 までは、check_use_attack を呼ばないうらの分岐に、おもての `GUARANTEE_ATTACK`（check_use_attack を使う）を付けていた。新しい文は、check_use_attack と先読みを呼ばない・check は形だけ・受理・必要なエネルギー・ワザの実行の完了を保証しない・受理のあとを予告しない、とする。本当のカードでは分けない
- 直したのは保証の文と実装の対応だけで、ゲームの処理・拒否の判定・裁定は変えていない。候補・入力・check・submit・状態遷移・乱数、おもてのワザの保証、judge（規則 6）は同じ。S1 監査の「不具合らしいものなし」は、ゲームの処理と拒否の判定の範囲の結論
- 確かめ: 修正の前後の応答の比べ（差は、うらの 4 例の `guarantees` の 4 項目だけ）、新しいテスト `tests/test_legal_actions_f1_v0_180.py`（8 件。元の文に戻すと失敗）、関連の 10 モジュール、版のあとの `preset_decks_v0_20`・`distribution`。検証用 AI の `v2_repeat` の行動・契約の値の指紋は変わらない（固定値は更新していない）。配布物の照らし（required=62・problems=0）、固定コミット `27ba35d7d325aabe4a8804c57e095e00fc3b81c6` の通常のインストールとスモーク
- 版は 0.180.0（`behavior_digest` が変わった。`instrumentation_digest`・道具の識別・判定の規則の版は同じ）。0.179.0 の記録・スナップショットは 0.180.0 では再実行・復元できない（既存の設計）
- 残る: GUI の追従、LOST_TARGET の根拠の登録（judge の規則 7）、ほかの保証の文の整理
- 詳細: [legal-actions-f1-face-down-attack-guarantee.md](legal-actions-f1-face-down-attack-guarantee.md)

## 検証用 AI: LOST_TARGET の根拠登録の設計（P1。2026-11-13。設計だけ・未実装）

- `UNSUPPORTED_SECRET_PLAN_LOST_TARGET` の経路を、本人のうらのカードを指定（P1）・相手のうらのカードを指定（P2）・決定への回答（P3）・使い手がうら・処理の中の指定に分け、最初の登録の対象を P1 に限った
- 根拠は、送信前の本人の観測（runner がエピソードの初めに取り、方策にも渡している view。`actors/<主体>.jsonl`）とエンジンのカードデータ（`card_is_basic_in_text`）。送信の値・診断だけでは本当のカードの条件を確かめられない。適用条件 L1〜L12、負のテスト N1〜N16、エンジンのテスト E1〜E6 を決めた
- 実装の順序: エンジンのテストだけの追加（版は 0.180.0 のまま）→ judge の規則 7（TOOL_VERSION 9 を推奨。計画・完了の形式は同じ）→ 別の単位での s1 への当て直し（変わるのは 2 行だけの見込み。保存済みの 8,904 送信への静的な事前評価で、条件を満たすのは対象の 2 件だけ）
- 採用の判断が残る: judge の入力を本人の観測へ広げるか（推奨: 広げる）、evidence の鍵（推奨: コード単位のまま）、根拠の矛盾の扱い（推奨: undetermined）。採らないなら undetermined を続ける
- 詳細: [verification-ai-lost-target-own-face-down-design.md](verification-ai-lost-target-own-face-down-design.md)

## 検証用 AI: LOST_TARGET の P1 の根拠登録（judge の規則 7。2026-11-14）

- エンジンの根拠テスト `tests/test_lost_target_own_face_down_v0_180.py`（E1〜E6）: おもての使い手の特殊能力で本人のたねでないうらを指定すると、状態・乱数・ログ・決定・相手と観戦者の観測を変えずに `UNSUPPORTED_SECRET_PLAN_LOST_TARGET` で拒否する。たね・ベイビィならおもてにして進む。エンジンの動作・版（0.180.0）・識別は変えていない
- judge の規則 7（`TOOL_VERSION` 9。計画・完了の形式は 6 のまま）: 送信前の本人の観測とカードデータ・`card_is_basic_in_text` で L1〜L12 をすべて確かめたときだけ known_stop。欠け・矛盾・対象外の経路は規則 6 と同じ undetermined（分類・停止方針も同じ）。単局の runner と `batch.judge_trace` は同じ `judge.submit_evidence` を呼ぶ
- 保存済みの s1・r1 への当て直し（2026-11-14。判定・比較だけ）: 記録時の判定の基礎は今と同じ（basis 一致）。変わったのは s1 の P1 の 2 行だけ（undetermined → known_stop）。r1 の P3 は undetermined のまま。ほかの行・受理の中身・終わり方は同じ。元の証跡は変えていない（設計文書 14 章）
- 残る: P2・P3 の登録
- 詳細: [verification-ai-lost-target-own-face-down-design.md](verification-ai-lost-target-own-face-down-design.md) 13 章

## 検証用 AI: LOST_TARGET の P3 の根拠登録の設計（2026-11-14。設計だけ・未実装）

- 決定への回答でうらのカードを指定する経路を、本人のうら（P3s。本当のカードで受理か拒否かが決まる）と相手のうら（P3o。本当のカードによらず同じコード）に分けた。保存済みの r1 の 1 件は P3s
- 推奨: P3s のうち、保存済みの実例の効果の型の `select_pokemon` だけを、送信前の本人の観測・カードデータ・エンジンの効果の登録で条件 D1〜D12 をすべて確かめたときだけ known_stop にする。記録の追加は要らない
- 登録は、コード単位の入口のまま P3 の項目を別の鍵で 1 つ足す（P1 の条件・理由は変えない）。basis は P3 用の 7 ファイル。規則 8・`TOOL_VERSION` 10・形式 6 のまま（推奨）
- 詳細: [verification-ai-lost-target-p3-decision-design.md](verification-ai-lost-target-p3-decision-design.md)

## エンジンの不具合の候補: 指定でおもてにした［KEEP］とエネルギー・リムーブ（2026-11-14。調査。v0.181 で修正）

- 相手のうらについたエネルギーをエネルギー・リムーブで選ぶと、内部の `RuntimeError` になる。本当のカードが［KEEP］を持つたねなら本物の処理で、ほかのカードでも置きかえの試しで起こる。
  - 原因: 回答時の指定でおもてにしたあと、［KEEP］を確かめ直さずにトラッシュする（`require_discard_not_voided` の確かめの漏れ）。
  - 構築盤面で確定した。new_game からの到達は未確認。
- 修正案（`resume` の段階 3 の確かめ）と、E12 の期待値が直し方で変わること: [verification-ai-e12-energy-removal-keep-investigation.md](verification-ai-e12-energy-removal-keep-investigation.md)

## v0.181: 指定でおもてにした［KEEP］とエネルギー・リムーブの修正（0.181.0）

- エネルギー・リムーブ・超エネルギーリムーブで、答えの指定でおもてにしたカードが［KEEP］を持つたねなら、決定の時点と同じ KP1（`UNRESOLVED_KEEP_PROTECTED_TARGET`）の通常の拒否にする。
  - v0.180 までは内部の `RuntimeError` だった。
  - 本当のカードによらず、同じコード・同じ文になる。新しい裁定は入れていない。
- behavior_digest と、検証用 AI の P1 の basis（`effects.py`）が変わった。道具の版・判定の規則・形式は同じ。配布の確かめの固定コミットは `a2b29e9`。
- 詳細: [v0.181 の修正](keep-designated-energy-removal-v0.181.md)

## v0.182: ポケモン交換おじさんの見せる 2 枚の識別（0.182.0）

- 出来事 `return_to_deck`・`reveal_from_deck` に、見せたカードの `card_id` を加えた（`zones` の 2 つの関数のキーワードの引数 `identify`。既定は偽で、交換おじさんの 2 か所だけが指定）。
  - 相手・観戦者が、見せた時点の閲覧用記録の出来事で識別できる。パソコン通信の `search_deck` は非公開のまま。
  - ほかの 18 の呼ぶ箇所・配信・観測・閲覧用記録の形式・乱数・決定・候補は変えていない。新しい裁定は入れていない。
- 状態: エンジンの出来事と閲覧用記録は修正済み。client_api（形式 1）のログの配信と GUI の表示は未実装。ほかの 18 の呼ぶ箇所と w1 の残り 57 件は未確認。
- behavior_digest と、検証用 AI の P1・P3 の basis が変わった。道具の版・判定の規則・形式は同じ。配布の確かめの固定コミットは `95206ec`。
- 詳細: [trader-reveal-identification-v0.182.md](trader-reveal-identification-v0.182.md)

## 検証用 AI: LOST_TARGET の P3s の規則 8（2026-11-14。エンジン 0.181.0 で実装）

- 判定の規則 8・`TOOL_VERSION` 10（計画・完了の形式は 6 のまま）。条件 D1〜D12 をすべて確かめたときだけ、根拠の鍵 `UNSUPPORTED_SECRET_PLAN_LOST_TARGET#P3` で known_stop にする（生の診断コードは変えない）。
- P3 用 basis は 7 ファイル。P1 の判定・理由・basis は変えていない。単局とバッチは同じ入口（`batch.judge_trace` に `basis_p3`）。
- 旧 r1（0.179.0 の記録）は `effects.py` が違うので basis が一致せず、当て直しても undetermined のまま（互換性の案は文書だけ）。
- 詳細: [P3 設計 10 章](verification-ai-lost-target-p3-decision-design.md)
- 次の小規模バッチの計画（通常の進行の枠 A と P3s 確認の枠 B）: [verification-ai-batch-plan-p3s-v0181.md](verification-ai-batch-plan-p3s-v0181.md)
  - 実行（vai-batch-t1・t2。14 局すべて完了）: B の回帰の局で P3s に到達し、規則 8 で known_stop。A の通常の進行は拒否・停止なし（同じ文書 10 章）
  - 開始の照合（約 11.7 秒）の原因の調査: [verification-ai-startup-check-investigation.md](history/verification-ai-startup-check-investigation.md)（エンジンのソースの毎回のコンパイル。改善案は設計だけ）
  - S-1（外部の pyc キャッシュ）を次のバッチの外側の手順にした（対戦なしで区間 11.8 → 1.74〜1.83 秒を確認）: [verification-ai-pyc-cache-procedure.md](verification-ai-pyc-cache-procedure.md)
  - 実運用（vai-batch-u1・4 局すべて完了）: 開始の照合 1.6〜1.7 秒、完全な照合・replay・観測の記録は従来どおり。S-1 を標準の手順にできると判断（同じ文書 9 章）
- 未確認の操作・決定・規約の経路の棚卸しと、次の小規模バッチ（選択肢の数を伏せる決定と S2A の続行規約）: [verification-ai-coverage-inventory-next-batch.md](verification-ai-coverage-inventory-next-batch.md)
  - 実行（vai-batch-w1〜w3・9 局すべて完了）: 伏せる 4 種類の決定の情報境界を観測の記録つきで確認（違反 0）、ER9 は規則 6 の条件を満たして known_stop、S2A の convention_applied を 3 閲覧者の公開ログで確認、既定の集合の準備の停止を受理 0 の観測で確認（[verification-ai-coverage-inventory-next-batch.md](verification-ai-coverage-inventory-next-batch.md) 10 章）
  - 選んだカードの公開の識別の確認: ポケモン交換おじさんでもどしたカードを相手・観戦者が識別できない（ログは uid だけ。公開不足の不具合候補。残り 6 分類は未調査）: [verification-ai-w1-publication-audit.md](verification-ai-w1-publication-audit.md)
  - 構築盤面での再現（もどす・探すの両方）と修正方式の設計（未実装。client_api がログを配らないので GUI の表示は別の段階）: [trader-reveal-identification-design.md](trader-reveal-identification-design.md)
  - client_api の可視ログの配信の設計（入口に読み取りの要求 `log`。受理の時点の写しを位置で返す。形式 1 のまま。未実装。GUI の接続層の `hidden.seed` の扱いも要る）: [client-api-visible-log-delivery-design.md](client-api-visible-log-delivery-design.md)
  - 0.185.0 で化石の発掘の山札の側（`reveal_from_deck` の `card_id`）とスロットゲームの束（`reveal_deck_top` の `card_ids`）を修正した（トラッシュの側は既存の公開のまま・GUI の束の表示と依存の更新は未実施・uid の方式全体は対象外）: [fossil-slot-reveal-v0.185.md](fossil-slot-reveal-v0.185.md)
  - 化石の発掘とスロットゲームの束の公開の要件と最小の修正仕様（設計だけ。推奨: 化石の発掘の山札の側に `identify=True`、`reveal_deck_top` に `cards` と並行の `card_ids`。未実装・版は変えていない）: [fossil-slot-reveal-identification-design.md](fossil-slot-reveal-identification-design.md)
  - 0.184.0 で D の 17 か所を修正した（見せたカードの `card_id`。共有のカードは実行していない・GUI の依存の更新は未実施・化石の発掘は判断待ち・スロットゲームの束全体は未修正）: [reveal-identify-v0.184.md](reveal-identify-v0.184.md)
  - D の 17 の呼ぶ箇所の構築盤面での再現（17 か所とも、相手・観戦者に届く出来事は uid だけで識別できない。非公開の対照は維持）と修正範囲の確定（各呼ぶ箇所の `identify=True`。修正は未着手。化石の発掘・スロットゲームの束全体は別の判断）: [reveal-call-sites-repro-fix-design.md](reveal-call-sites-repro-fix-design.md)
  - 交換おじさん以外の 18 の呼ぶ箇所の静的な分類: 識別の公開が要るのに出来事が uid だけ（交換おじさんと同じ原因の候補）17・未確定 1（化石の発掘）。実際の盤面・配信では未確認・修正は未着手: [reveal-call-sites-identification-audit.md](reveal-call-sites-identification-audit.md)
  - w1 の公開の監査の残り 57 件（保存済みの記録）: 識別できる 32・正しく非公開 21・交換おじさんの探したカードの既知の不具合 4（0.182.0 の修正範囲）・新しい候補 0。w1 の 61 件はすべて確かめた: [verification-ai-w1-publication-audit-remaining.md](verification-ai-w1-publication-audit-remaining.md)
  - 0.183.0 でエンジンの側を実装した（要求 `log`・閲覧者ごとの写し・最大 256 件・`baseline_end`・`CLIENT_LOG_POSITION_UNKNOWN`。GUI の接続・安全検査・表示は未実装）: [client-api-visible-log-v0.183.md](client-api-visible-log-v0.183.md)
  - 0.182.0 で案 A を実装した（`return_to_deck`・`reveal_from_deck` に `card_id`。交換おじさんの 2 か所だけ）。エンジンの出来事と閲覧用記録は修正済み、client_api の配信・GUI は未実装、ほかの 18 の呼ぶ箇所と w1 の残り 57 件は未確認: [trader-reveal-identification-v0.182.md](trader-reveal-identification-v0.182.md)

### 以前の記録（実装待ちのとき）

- エンジンの根拠テスト E7〜E11（本人のうら）は成功した。judge の規則 8・`TOOL_VERSION` 10 は未実装。
- 上の不具合の候補は P3s の条件に影響しない。影響するのは P3o の性質の記録（E12）の扱いだけ（調査の文書 9 章）
- 0.181.0 で E12 の期待値は KP1 に変わった。再開するときの基点・basis の注意: [v0.181 の修正](keep-designated-energy-removal-v0.181.md) 9 章

## 2026-11-15: 現在の完了・未完了一覧（調査と文書だけ）

- エンジン・検証用 AI・GUI の今の状態を、[現在の完了・未完了一覧](project-status-ledger-v0185.md) にまとめた（参照: エンジンの main `b1e4430`・GUI の main `593be09`）
- 上の v0.182 の節の「client_api のログの配信と GUI の表示は未実装」は、その時点の記述。0.183.0 と GUI の追従で実装した（元の行は書きかえていない）
- 受理の前に未裁定で範囲の外になった候補の内訳（2026-11-15。保存済みの記録の読み取りだけ）: 棚卸しの延べは 2 倍の誤りで、13 バッチの正しい値は `play_trainer` 5,052・`discard_from_play` 317・`use_stadium` 18。停止コードは記録になく、カードを直接特定できたのは `use_stadium` と、選ばれた `play_trainer` の未裁定の選択肢（5 種類のトレーナー。どれも既知の未裁定）だけ: [受理の前の未裁定の候補の内訳](history/prestop-ruling-breakdown.md)
- 範囲の外にした未裁定の候補のカードを検証者用の記録に残す機能の設計（2026-11-15。設計だけ・未実装。エンジンは変えない。runner の範囲のあとに本人の入口へ inputs を 1 回・計画で明示的に有効・計画と完了の形式 7・TOOL_VERSION 11 の案）: [記録の追加の設計](prestop-record-design.md)
- 範囲の外にした未裁定の候補の inputs を検証者用に記録する機能の実装（2026-11-15。検証用 AI だけ。エンジンは変えない。計画の `prestop_inputs` で明示的に有効・`prestop/inputs.jsonl`・`summary.json`・局ごとの上限 256 回・16 KiB・1 MiB・照合式・TOOL_VERSION 11・計画と完了の形式 7・判定の規則 8 は同じ。初回の限定バッチは未実施）: [記録の追加の設計と実装](prestop-record-design.md) 11 章
- 未裁定の候補の inputs の記録の初回の小規模確認バッチの計画（2026-11-15。設計だけ・未実行。L67-U どうし・rules-v2 と boundary・seed 6001（回帰）と 9001（新しい）・4 局・300 秒・512 MiB・観測と prestop の記録あり・S-1）: [初回の小規模確認バッチの計画](history/prestop-first-batch-plan.md)
- 未裁定の候補の inputs の記録の初回確認バッチ vai-batch-x1（2026-11-15。L67-U どうし・rules-v2 と boundary・seed 6001（回帰）と 9001・観測と prestop の記録あり・S-1）: 4 局すべて完了・R1〜R6 成立・記録用の取得は累積時間の約 0.017%・新しい 4 局だけのカード別の内訳（突風・きずぐすり・ポケモンいれかえ、discard_from_play はすべて本人のうら）。少数局で頻度・網羅性は推定しない: [初回確認バッチ vai-batch-x1 の結果](history/prestop-first-batch-plan.md) 9 章
- 突風・きずぐすり・ポケモンいれかえの受理の前の未裁定の整理（2026-11-15。調査・文書化だけ。新しい裁定は決めていない）: 主な条件はどれも「効果の対象がないときに使えるか」（停止の台帳の分類 C・DEC-USE-WITHOUT-EFFECT）。突風だけは印刷の文面と最新の説明の食い違い（GW5・kyuura の論点）。x1 の記録に停止コードはなく、実際のコードは決められない: [突風・きずぐすり・ポケモンいれかえの受理の前の未裁定の整理](prestop-three-trainers.md)
- prestop の記録と本人向けの観測の対応づけの設計（2026-11-15。設計だけ・未実装）: (局の試行, episode) で actors の position の行に一意に結べる（x1 の 95 行すべて）。3 枚の主な条件を成立・不成立・判定不能に分け、停止の原因とはしない。派生の記録は元のバッチの外: [prestop と本人向けの観測の対応づけの設計](prestop-observation-link-design.md)。→ 証跡の側の読み取り専用のスクリプトで x1 の 4 局に適用した（127 行すべて対応・3 条件はすべて成立・L1〜L7 成立）: 同じ文書の 8 章（きずぐすりの境界条件の変更は 9 章）。→ 突風の GW5（相手に控えがいないときに使えるか）の判断用の資料（2026-11-15。裁定は決めていない。A 現状維持・B 使えない・C 使えて入れ替えないの比較。推奨は現状維持と追加資料）: [突風の GW5 の判断用の資料](gust-gw5-decision.md)。→ 突風・ポケモンいれかえ・きずぐすりの未裁定の場面のプレイ用の規約の判断一覧（2026-11-15。未採用・未実装。推奨は 3 条件とも B（使えない・消費しない）を別の続行規約として新しい開発用の集合に入れる案。厳密は停止のまま）: [3 枚のトレーナーのプレイ用の規約](play-convention-three-trainers.md)。→ 0.186.0: 利用者の採用で、続行規約 PC-GUST-WITHOUT-OPPONENT-BENCH・PC-SWITCH-WITHOUT-BENCH・PC-POTION-WITHOUT-DAMAGE と開発用の集合 CS-KYUURA-PLAY-TR3@1 を実装した（プレイ用の取り決め。厳密側の未裁定は残る。既定では有効にならない。停止の方針の台帳の作り直しと GUI の選択・表示は別の単位）: [v0.186](play-convention-tr3-v0.186.md)。→ 停止の方針の台帳を作り直したときの差を調べて分類した（2026-11-15。調査だけ。台帳・実行時のデータは変えていない。A 1,558・B 2・C 73・D 38・E 0・F 3。実行時の動作への影響なし。同期すると場面の索引が変わる）: [停止の方針の台帳の生成の差の調査](stop-ledger-drift-audit.md)。→ 生成の道具の F（規約の除外の注記を止める箇所に数える）を直し、TR3 の採用の記録を道具の入力に加えた（台帳・実行時のデータ・版は変えていない。隔離した生成で F の 3 件が消え TR3 の記録の 8 件だけが加わる）: 同じ文書の 8 章。→ テスト・道具だけの語 12 件の扱いを設計した（2026-11-15。設計だけ・未採用。架空の値 9・変異の値 1・過去の実在のコード 1・識別子 1。推奨は B）: [テスト・道具だけの語の扱い](test-only-token-design.md)。→ 2026-11-16: 案 B を採用し、生成の道具（役割の登録・判定・検査・台帳の schema 2）と限定テストを実装した。隔離した生成で場面 390・active 399、12 件は役割どおり。正式な台帳・場面の索引・設計案の同期と版上げは次の単位: 同じ文書の 9 章。→ 0.187.0 で正式に同期した（台帳 schema 2・場面 390・設計案の行 391。停止コード → 場面の対応・ゲームの処理・規約・診断のカタログは不変。配布の確かめ済み。GUI の依存の更新は別の単位）: [v0.187](token-sync-v0.187.md)
- エンジン 0.187.0 と GUI の追従までの今の状態を、[現在の完了・未完了一覧（0.187.0）](project-status-ledger-v0187.md) にまとめた（2026-11-16。状態の整理と文書化だけ）。上の prestop の記録の設計・初回確認バッチの計画・観測の対応づけの設計の行の「設計だけ・未実装」「未実行」はそれぞれの時点の記述で、実装・x1 の実行・x1 への適用まで済んだ（同じ一覧の C-PRESTOP-REC・C-OBSLINK）。v0.187 の行の「GUI の依存の更新は別の単位」は、GUI `bf1e3b6` で追従した（C-GUI0187。GUI の main 未統合）。残るのは、3 条件の史実の裁定（U-TR3-RULINGS）・x1 の停止コード（U-X1CODE）・x1 のほかのバッチへの対応づけ（U-OBS-OTHER）・TR3 の new_game での到達（L-TR3 の限界）・main への統合（M-ENGINE・M-GUI）
- TR3 を明示した new_game の小規模確認バッチの計画（2026-11-16。計画だけ・未実行。L67-U どうし・`CS-KYUURA-PLAY-TR3@1`・rules-v2 と boundary・seed 9002・9003・4 局・観測と prestop あり。規約による使用不可は prestop の未裁定と別に、選ばれた候補の inputs（直接）と `no_eligible_card` の局面の本人の観測（間接）から数える。エンジン・検証用 AI は変えない）: [TR3 の new_game 確認バッチの計画](history/tr3-newgame-batch-plan.md)。TR3 の実装・GUI の追従の完了（状態台帳の L-TR3）は変えない
- TR3 を明示した new_game の小規模確認バッチ vai-batch-tr3n1 の実行（2026-11-16。0.187.0・実行コミット `f69459a`。エンジン・検証用 AI は変えていない）: 4 局すべて完了・game_over・照合（保存・判定・replay・観測・prestop・キャッシュ）はすべて成立。3 規約とも inputs の選択肢に規約 ID つきで出た（直接）。規約で使えない選択肢の選択・check・送信は 0、規約による断りも 0。`no_eligible_card` の候補（117 局面）は方策が選ばず、本人の観測では 3 条件と矛盾なし（間接。規約 ID の直接の記録ではない）。カードを消費しないことは送っていないので既存の構築盤面のテストに依る: [TR3 の new_game 確認バッチ](history/tr3-newgame-batch-plan.md) 10 章
- LOST_TARGET の P2・P3o（相手のうらを指定する経路）の known_stop の根拠条件の設計（2026-11-16。調査・設計だけ。判定の規則・エンジン・検証用 AI は変えていない）: 相手のうらの指定は、エンジンがありうるカードの公開の一覧で試すので結果が相手の正体によらない。P2 は最小の経路 P2-min（使い手がおもて・source・target・相手のうら 1 匹・本人のうらなし）を条件 Q1〜Q11 で登録できる（A。相手の real・完全な記録を使わない）。P3o は決定の再開先・効果が記録になく、効果ごとに試しの順で別のコードになる（エネルギー・リムーブは KP1）ので undetermined を維持（C）。保存例は P2・P3o とも見つかっていない: [P2・P3o の根拠条件の設計](verification-ai-lost-target-p2-p3o-design.md)
- LOST_TARGET の P2-min の判定の根拠の実装（2026-11-16。判定の規則 9・TOOL_VERSION 12・P2 用 basis 7 ファイル。エンジンは変えていない。計画・完了の形式 7 は同じ）: 限定の経路はゲンガーの［のろい］（効果の型 MoveOpponentDamageCounter）の target に相手のうらを 1 匹だけ指定し、source は相手のおもて（source にうらを指定すると、エンジンはたねの代表の試しで NO_DAMAGE_COUNTERS を先に出すので外した）。エンジンの前提テスト 8（相手の正体によらない同じ拒否・状態の不変・S1〜S3）と judge の正負 18。構築盤面を本物の runner に通し、相手の正体の 5 区分で単局とバッチと保存の形の判定が同じ known_stop。P2 の全体ではない・new_game からの到達は未確認・P3o は未登録・旧記録の再判定はしていない: [P2・P3o の根拠条件の設計](verification-ai-lost-target-p2-p3o-design.md) 9 章
- P2-min の new_game 小規模確認バッチの計画（2026-11-16。計画だけ・未実行。P2-min の実装の完了は変えない）: 主体 0 は明示リスト P42（tools/existing_effect_games.py の DECKS["P42"] を改変せずに写した新しいファイル。ゲンガー 2）、主体 1 は L67-U（マチスの秘策 4）、boundary だけ・TR3・seed 9004・9005・2 局・観測と prestop あり。出現の条件は静的に説明できる（target の相手のうらは unverified で boundary の範囲に入る）が、出現は保証しない。到達の段階を記録から直接・独立に数え、未出現と候補や入力の不具合を分ける: [P2-min の new_game 小規模確認バッチの計画](history/p2-min-batch-plan.md)
- P2-min の new_game 小規模確認バッチ vai-batch-p2n1 の実行（2026-11-16。0.187.0・TOOL_VERSION 12・規則 9・実行コミット `0069029`。エンジン・judge・方策は変えていない）: 2 局すべて完了・game_over・照合（保存・判定・replay・観測・prestop・キャッシュ）はすべて成立。到達の段階は、ゲンガーが場に出た局面 102・［のろい］が候補に出た局面 29・相手のダメージのあるおもてとうらが同時の局面 0 で、P2-min の送信と規則 9 の known_stop は 0（未出現）。［のろい］の送信 8 はどれも相手のおもてへの受理。未出現は実装の不良とは扱わない（構築盤面の確認は P2 の設計 9 章）。うらが相手の番まで残らなかった理由は特定していない: [P2-min の new_game 小規模確認バッチ](history/p2-min-batch-plan.md) 10 章
- vai-batch-p2n1 のマチスの秘策の使用のあとの追跡（2026-11-16。保存済みの 2 局の読み取りだけ）: 前回の「4 回・3 回使った」は使用の送信が受理された数（訂正）。7 回のうち、裏向きのカードを置いたのは 1 回だけで（ほかはベンチが満杯で決定なし 4・0 枚の回答 2）、その 1 回も同じ番に持ち主の進化の操作でおもてにされてトラッシュされた（P42 の次の行動の前）。P42 の行動時まで残った裏向きのカードは 0 で、P42 の側の観測 0 の集計と矛盾しない。P2-min は未出現のまま: [P2-min の new_game 小規模確認バッチ](history/p2-min-batch-plan.md) 10.6 節
- UNRESOLVED_RECOVER_ZERO_ENERGY の判定の根拠条件の設計（2026-11-16。調査・設計だけ。judge・エンジンは変えていない）: vai-batch-p2n1 の 2 局目の 1 件は、ゴースのエナジーへんかんの決定（recover_energy・0〜2・選べるもの 4）への 0 枚の回答で、受理の前に拒否され、同じ決定が残った（観測とログは前後で同じ）。投げる箇所は 1 つ（resolution/programs.py の RecoverEnergy.resume）。結論は A（記録の値と basis で確かめる限定した known_stop の条件 R1〜R12。実装するなら判定の規則 10・TOOL_VERSION 13 の想定）: [UNRESOLVED_RECOVER_ZERO_ENERGY の根拠条件の設計](verification-ai-recover-zero-energy-design.md)
- 検証用 AI の判定の規則 10（2026-11-16。TOOL_VERSION 13。エンジンは変えていない）: UNRESOLVED_RECOVER_ZERO_ENERGY（エナジーへんかんの決定への 0 枚の答え）を、記録した送信の値・本人の送信前の観測・決定を出した経路（本人の印刷のワザか、ピッピ・ピクシーのゆびをふる）・専用の basis（kyuura-recover-zero-basis-sha256/1。8 ファイル）で、条件 R1〜R11・R13 をすべて確かめ、ほかの根拠の規則と重ならないとき（R12）だけ known_stop にする。メタモンの［へんしん］などほかの経路は対象の外。構築盤面で単局・バッチ・保存した形からの読み直しの判定が一致。vai-batch-p2n1 の保存済みの判定の正式な再判定はしていない: [UNRESOLVED_RECOVER_ZERO_ENERGY の根拠条件の設計](verification-ai-recover-zero-energy-design.md) 8 章
- 判定の規則 10 の派生評価（2026-11-16。読み取りだけ）: 保存済みの vai-batch-p2n1 の 2 局に今の batch.judge_trace を当て、結果を元のバッチの外に保存した。元の規則 9 の判定（judge.json・COMPLETE など）は変えていない。457 の送信行が 1 対 1 に対応し、UNRESOLVED_RECOVER_ZERO_ENERGY の 1 行だけが known_stop になり、ほかの判定の内容は不変（差は規則の版と、その 1 行から決まる集計だけ）。basis は記録の behavior_digest が評価のソースと同じで 8 ファイルを覆うことで確かめた（basis_r は渡していない）。単局・バッチ・再生成が一致。P2-min の new_game 未出現は変わらず、H4 の未裁定そのものは解決していない: [UNRESOLVED_RECOVER_ZERO_ENERGY の根拠条件の設計](verification-ai-recover-zero-energy-design.md) 9 章
- R-2（本人のうらのバトル場のポケモンのワザといっしょに選ぶもの）の設計（2026-11-16。調査・設計だけ。エンジン・API は変えていない）: 3 種の宣言といっしょのもののうち、うらの使い手で起こり本人の知識と公開の場だけで決まるのはクチバシティジムのコインだけ。推奨は B（それだけを unverified で示し、ほかは R-2 の residual のまま）。規則 10（UNRESOLVED_RECOVER_ZERO_ENERGY）の実装と派生評価は完了のまま（H4 の未裁定そのものは別）: [R-2 の情報境界と API の扱いの設計](legal-actions-r2-face-down-declaration-design.md)
- v0.188（R-2 の初回対応。2026-11-16）: 本人のうらのバトル場のポケモンのワザの宣言に、クチバシティジムのコインだけを unverified で示す（場のスタジアムと、本人の本当のカードの名前・特殊能力の有無で決まるとき。たねでなくても示す。特殊能力を持つ本当のカードは対象外）。実行・コインを投げることは保証しない（たねの 32 ワザのうち 25 ワザで、コインつきの宣言はエンジンの既存の先読みが拒否する）。R-2 のほかの追加選択は未対応で residual に残る。規則 10 の専用 basis が変わる（旧記録は記録時の basis_r）。GUI の表示・送信の確かめは別の単位: [r2-stadium-coin-v0.188](r2-stadium-coin-v0.188.md)
- R-2 のコインつきの宣言の拒否の調査（2026-11-16。調査・設計だけ。エンジンは変えていない）: コイン入力の提示は実装済み（0.188.0）。多くの宣言がエンジンに拒否される制約は、先読みがほかの結果を公開の前の状態で試す処理の順の不整合（B）と分類し、最小の修正（flow._use_attack の複製の元）を設計した（未実装。判断 D-PF-1〜3）。GUI の確かめは未実施。R-2 のほかの追加選択は未対応: [先読みの FD1 の調査と修正設計](r2-coin-preflight-design.md)
- v0.189（2026-11-16）: 先読みの状態の不整合を 0.189.0 で修正した（おもてにしたうらの使い手のワザで、ほかの結果を公開のあとの状態から試す。32 ワザの FD1 は 85 回 → 0 回。VM1・ほかのカードの FD1 は維持）。コイン入力の提示は 0.188.0 で実装済み。R-2 のほかの追加選択は未対応。GUI の依存の更新・表示・送信の確かめは別の単位: [r2-coin-preflight-v0.189](r2-coin-preflight-v0.189.md)
- 停止の方針の台帳の同期（2026-11-17）: 停止の方針の台帳を 0.189.0 のコードへ同期した（生成物だけ。差はテストの参照・表示の上限・flow.py の行の位置だけで、未分類 0。場面の索引・診断のカタログ・識別は不変）。上の v0.189 の行の「台帳の同期は別の単位」はこの同期で済んだ: [stop-ledger-sync-v0.189](stop-ledger-sync-v0.189.md)
- R-2 の残りの調査（2026-11-17。調査・設計だけ）: R-2 の残りのワザといっしょに宣言する特殊能力（［めいれい］・［XXXXX］・［ANGER］・［すいりょくはつでん］）を調べ、次の 1 範囲を設計した（未実装。推奨: ［めいれい］の限定提示（B）。［XXXXX］・［ANGER］は別の単位（C）、［すいりょくはつでん］の変身の経路は今のまま（A）。判断 D-R2W-1〜4）。コインの限定提示・先読み修正・GUI の追従・台帳の同期は完了のまま: [R-2 の残り（ワザといっしょに宣言する特殊能力）の設計](r2-with-power-design.md)
- v0.190（2026-11-17）: R-2 の［めいれい］の限定提示を実装した（0.190.0。R-2 全体の解消ではない）。うらのバトル場のワザの宣言の 2 段目に、本当のカードが特殊能力を持たず印刷の名前が対象と完全に同じで、持ち主がおもて・力が消えていない・使えない効果がないときだけ、持ち主ごとに unverified で示す。直接のコマンドの前提確認と API 経由の結果は一致。アンノーン系・［すいりょくはつでん］は対象外、実行を保証しない契約は維持、GUI の表示・送信の確かめは別の単位: [v0.190 の文書](r2-with-power-v0.190.md)
- R-2 のアンノーンの調査（2026-11-17。調査・設計だけ）: アンノーンの［XXXXX］・［ANGER］の、うらの使い手を公開したあとの影響を効果型ごとに分類し、次の 1 範囲を設計した（調査・設計だけ。未実装。登録は 26 枚・能力名 26・効果型 22・持ち主 2 で前回と一致。推奨: 別のおもての持ち主の［XXXXX］・［ANGER］（A）。自己持ち主は B で対象外、変身の経路は C、XP1・NT1 は送信のときの既存の停止のまま予告しない。判断 D-R2U-1〜5）。［めいれい］の実装・GUI の追従・コイン・先読み修正・台帳の同期は完了のまま: [R-2 の残り（アンノーンの［XXXXX］・［ANGER］）の設計](r2-unown-design.md)
- v0.191（2026-11-17）: R-2 のアンノーンの［XXXXX］・［ANGER］の限定提示を実装した（0.191.0。別のおもての持ち主の 2 能力だけで、R-2 全体の解消ではない）。うらのバトル場のアンノーンのワザの宣言の 2 段目に、本当のカードの名前のグループが対象と同じで特殊能力の型がすべて分類済みの 22 型、ワザがめざめるパワー、持ち主が使い手と別のおもて・力が消えていない・使えない効果がない・この番のほかの X の記録がないときだけ、持ち主ごとに unverified で示す（実行を保証しない入力の提示）。自己持ち主・変身の経路・［すいりょくはつでん］は対象外、XP1・NT1・v0.4b の未裁定は維持（候補で予測しない）。直接のコマンドの前提確認と API 経由の結果は一致。GUI の表示・送信と通常の対戦での到達は未確認。配布の確かめの固定コミットは `084157d`: [v0.191 の文書](r2-unown-v0.191.md)
- R-2 のアンノーンの自己持ち主の調査（2026-11-17。調査・設計だけ）: R-2 のアンノーンの自己持ち主（うらの使い手自身の［XXXXX］・［ANGER］。R3）を調べ、設計した（調査・設計だけ。未実装）。公開の前の本人の知識（本当のカードの登録の力・型・たね・ベイビィでない）と公開の場（持続する効果がない・場の力を消す効果・この番の記録）から、公開のあとの適格性を構造的に決められる（仮の力の評価。前提テストが条件）。推奨は両能力をいっしょに B（閉じた 22 型は広げない。［ANGER］の自己は不変条件で追加 0 だが、効果 0 の選択を除かない既存の原則と同じ。代案は［XXXXX］だけ）。判断 D-R3-1〜5。別の持ち主の 2 能力（0.191.0・GUI の追従）は完了済みのまま: [自己持ち主の設計](r2-unown-self-holder-design.md)
- v0.192（2026-11-18）: R-2 のアンノーンの自己持ち主の限定提示を実装した（0.192.0。うらのバトル場のアンノーンX・A 自身の［XXXXX］・［ANGER］の 2 能力だけで、R-2 全体の解消ではない）。本当のカードがたね（ベイビィでない）・特殊能力の型がすべて分類済みの 22 型（広げない）・最初のワザといっしょに使う力の登録が［XXXXX］・［ANGER］・ワザがめざめるパワーで、使い手が力を止める・使えない効果を受けず、力が場の効果で消えておらず、この番のほかの X の記録がないときだけ、使い手自身の力（値は使い手の場の番号）を別の持ち主より先にunverified で示す（実行を保証しない入力の提示。公開・エンジンの確かめを呼ばない）。効果 0 の［ANGER］も選べるが効果は保証しない（note で量を予告しない）。別の持ち主の 2 能力（0.191.0）は維持、変身の経路・［すいりょくはつでん］は未対応、XP1・NT1・v0.4b の未裁定は維持。前提テスト P1〜P5 で公開の前の仮の評価と直接のコマンドが一致。GUI の表示・送信と通常の対戦での到達は未確認。配布の確かめの固定コミットは `5808739`: [v0.192 の文書](r2-unown-self-holder-v0.192.md)
- R-2 の変身の経路と［すいりょくはつでん］の調査（2026-11-18。調査・設計だけ）: R-2 に残る変身の経路（TF・R4）と［すいりょくはつでん］を調べ、設計した（調査・設計だけ。未実装）。経路 12 を分け、B に当たる経路はない。ランターン自身がうら（公開でトラッシュ。前回のトラッシュの説明はこの経路だけ）・［すごいへんしん］・「ばける」・ワザの供給・相手のバトル場がうら（相手の秘密が要る）・空・写せない場合は A。うらの化石のメタモンが公開のあとに相手のおもての姿になる経路（ランターン・アンノーン・ほか）は C: 姿は公開の場から計算できるが、写した with-attack の力が写した力の確かめを通らない・TE1 を聞かない・公開したメタモンの姿の固定の時点の 3 点が静的に未確認。推奨する次の 1 単位は C-TF0（変身の経路の前提確認。提示もエンジンも変えない）。判断 D-TF-1〜5。自己持ち主・別の持ち主・コイン・［めいれい］・先読み修正・GUI の追従は完了済みのまま: [変身の経路と［すいりょくはつでん］の設計](r2-transform-hydro-design.md)
- R-2 の変身の経路の前提確認 C-TF0（2026-11-18。前提確認・限定テスト・分類）: C-TF0（構築盤面の直接のコマンド。new_game からの到達ではない。候補・入力 API は未対応のまま）: SF1（写した with-attack の力が `UNSUPPORTED_TRANSFORM_COPIED_POWER` を通らない。おもてのメタモンでも起こり、候補にも出る）と SF3（ほかの変身できるポケモンがいると公開したメタモンの姿を固定しない。RX1 で止まる）は不具合候補（B）、SF2 は SF1 に従属（水だけの数え方は C）、card 指定は A、SF4 は将来の制約。推奨する次の単位は C-TF1（SF1 の修正）。T1 の候補は保留のまま。コイン・［めいれい］・アンノーンの自己／別の持ち主は完了済みのまま: [変身の経路の前提確認 C-TF0](r2-transform-hydro-design.md)（9 章）
- v0.193（2026-11-18）: C-TF1（0.193.0）: 変身で写した、ワザといっしょに宣言する特殊能力（［すいりょくはつでん］の `attack_power`・［XXXXX］・［ANGER］の `with_power`・`with_powers`）に、v0.124 の既存の確かめ `copied_declared_power_problem` を当てた（`COPY_VERIFIED_DECLARED` になければ既存の `UNSUPPORTED_TRANSFORM_COPIED_POWER` で宣言を拒否。新しい裁定・停止コード・規約ではなく、既存の制限の適用漏れ（C-TF0 の SF1）の修正）。入力 API は、おもての使い手の 2 段目で同じ確かめが止める写した力を示さない（直接のコマンドと一致。本来の持ち主・写していない別の持ち主は変えない）。SF2 の写した［すいりょくはつでん］の経路は未対応の拒否になり、数え方の裁定は未決のまま。SF3（姿の固定）と裏向きメタモンの候補（no_printed_attack の保留）は残件、GUI の依存の更新は別の単位。配布の確かめの固定コミットは `a85b773`: [v0.193 の文書](r2-transform-copied-power-v0.193.md)
- R-2 の変身の経路 C-TF2（2026-11-18。調査・修正設計だけ）: C-TF2（2026-11-18。調査・修正設計・文書化だけ。エンジンは 0.193.0 のまま）: SF3 の原因を確定した（入口の固定 `engine.py:915` は公開の前でうらの使い手を入れず、ワザの始めの固定 `flow.py:167` は固定情報が空でなければ何もしない。「固定情報が空でない」と「公開した攻撃者も固定済み」は別）。推奨は案 A（公開の直後に、公開した攻撃者だけを既存の固定へ足す。ほかの項目は変えない。先読み・決定の再開・拒否の巻き戻しと整合）。**SF3 の修正は未実装**で、C-TF1 の完了は維持。前回の台帳差分の内訳の単位の混同（路では 213＋10＋3＝226）と、API の限定例外（`CANDIDATE_INPUT_INVALID`）の文書の訂正候補 AC-1〜3 を記録した。判断 D-TF-9〜13: [C-TF2 の修正設計](r2-transform-frozen-reveal-design.md)
- v0.194（2026-11-18）: C-TF2 の実装（0.194.0）: ワザの宣言でおもてにしたうらの使い手の姿を、公開の直後（ワザの使用の確かめ・先読み・コスト・コイン・効果の前）に既存の固定へ足した（`effects.freeze_revealed_form` を `engine._reveal_for_action` の `UseAttack` だけから呼ぶ。ほかの項目の値と並びは変えない）。SF3 の盤面は、おもての対照と同じ姿・ダメージ（きつねびでフシギダネ 20・ゼニガメ 10・相手のメタモン 10）で処理する。FD1・C-TF1 の写した力の拒否・L1・D1・裏向きメタモンの候補の保留（`no_printed_attack`）は今のまま。0.193.0 の決定待ちの snapshot は既存の識別の検査で復元しない。behavior と P1・P2・P3・規則 10 の basis が変わり、instrumentation・道具・判定の規則・形式は変わらない。配布の確かめの固定コミットは `f747dc9`。SF3-P・SF5・O-REV・SF4・AC-1〜3・GUI の依存の更新は別の単位: [v0.194 の文書](r2-transform-frozen-reveal-v0.194.md)
- R-2 の変身の経路 T1 の再設計（2026-11-19。設計だけ。エンジンは 0.194.0 のまま）: うらの化石のメタモンに、相手のおもてのバトル場のカードを写すと決まるときだけ、段 1 に写す相手の印刷のワザだけを示す最小案を、条件つきで実装に進めてよいと判断した。値は `("attack", 写す相手のワザの位置, 写す相手のいちばん上の uid)`（C-TF0 の記録の PT2 で `card=None` と 12 組一致、違う uid・番号は `INVALID_ATTACK`）。相手がうら・不在・写す相手が対象外・場に抑止の元があるときは今の保留（`no_printed_attack`）のまま。段 2・［すいりょくはつでん］の数え方は別の単位。判断 D-T1-1〜6: [T1 の再設計](r2-transform-face-down-offer-design.md)
- 0.194.0・TR3 で対戦を妨げる未裁定を測るバッチの計画（2026-11-19。計画だけ・未実行。エンジン・検証用 AI・規約・GUI は変えていない）: rules-v2・`CS-KYUURA-PLAY-TR3@1`・観測と prestop あり・逐次。条件 4（L67-U どうし・固定デッキ v2 の組・P42 対 L67-U・LUCKY_DECK 対 CONNECT_DECK）、先行 4 局（seed 9006）と本実行 最大 24 局（9007〜9012）。対戦の終了・拒否・未裁定による手の減少（候補全体と選択肢を分ける）・規約と入力 API の制約を別に数え、候補と選択肢の記録に停止のコードがないことを「コード不明」「静的な照合」として分ける: [TR3 の未裁定のバッチの計画](tr3-unresolved-batch-plan.md)
- 0.194.0・TR3 の未裁定の監査の先行 4 局（2026-11-19。実行コミット `891e1fb`。エンジン・検証用 AI・規約・GUI・版は変えていない）: 8 計画を固定（照合の問題 0）し、先行 4 局はすべて完了・game_over・照合（保存・判定・replay・観測・prestop・キャッシュ）が成立。P-1〜P-8 がすべて成立し残予算も足りるので、本実行へ進めると判定した（本実行の 24 局は未着手）。拒否は `UNRESOLVED_RECOVER_ZERO_ENERGY` の 4（同じ局面で回答し直して続いた）。4 局だけで順位・頻度は出さない: [TR3 の未裁定のバッチの計画](tr3-unresolved-batch-plan.md) 12 章
- 0.194.0・TR3 の未裁定の監査の本実行（2026-11-19。実行コミット `891e1fb`。エンジン・検証用 AI・規約・GUI・版は変えていない）: 固定した 4 計画の 24 局をすべて実行し、24 局とも完了・game_over・照合が成立（途中の停止・未着手 0）。対戦を終わらせた未裁定は 0。拒否は `UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE` 3・`UNRESOLVED_RECOVER_ZERO_ENERGY` 1（どれも回答し直して続いた）。複数局で手を減らした条件から、プレイ用規約の候補を 3 件（`UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY`・`UNRESOLVED_POTION_UNDAMAGED_TARGET`・`UNRESOLVED_ENERGY_RETRIEVAL_WITHOUT_TARGET`。どれもソースによる静的な照合）に絞った。採用は別の単位: [TR3 の未裁定のバッチの計画](tr3-unresolved-batch-plan.md) 13 章
- きずぐすりの対象選択（ダメージのない自分のポケモン）のプレイ用規約の設計（2026-11-19。設計だけ・未採用・未実装。規約・コード・版は変えていない）: TR3 の本実行の 8 局・13 局面を保存記録で照合した（欠け・矛盾 0。未裁定の選択肢 37 個はすべてダメージ 0 の自分のポケモン、有効な対象は毎回 1 以上、方策はそれを選び受理）。今の方策は未裁定の選択肢を選ばないので、減らせるのは未裁定の選択肢の表示だけ（入力不能・拒否・終了は 0）。推奨は、明示して選んだ新しい開発用の集合（案 `CS-KYUURA-PLAY-TR4@1`）でだけダメージ 0 の対象を規約による使用不可（案 `PC-POTION-UNDAMAGED-TARGET@1`）にし、`CS-KYUURA-PLAY-TR3@1` と厳密側は変えない案: [きずぐすりの対象選択のプレイ用規約](play-convention-potion-target.md)
- FD1: うらのポケモンを場からすてる手の照合と設計（2026-11-19。設計だけ・未採用・未実装。規約・コード・版は変えていない。きずぐすりの対象選択の規約は設計済み・採用保留）: TR3 の本実行の延べ 26・20 局面・9 局を保存記録で照合した（欠け・矛盾 0。選択肢はどれも主体自身のベンチのマチスの秘策のうらのカードで、相手・観戦者には正体が見えない。おもてにする候補はいつも実行できた）。FD1 は拒否の理由の文で名前を読むためで、本当のカードによらない。正体によらない根拠では実行できる手を増やせない（公開の値の適格は全部か無しか。全部を許すと文面にない手になり、本当の化石・人形をトラッシュする結果はおもてにする操作で今も届く）。推奨は現状維持: [FD1 のうらのポケモンを場からすてる手の設計](fd1-face-down-discard-design.md)
- ER9: エネルギー回収の回収の決定に 0 枚と答えたときのプレイ用規約の設計（2026-11-20。設計だけ・未採用・未実装。規約・コード・版は変えていない。きずぐすりの対象選択の規約は設計済み・採用保留、FD1 は現状維持の推奨）: TR3 の本実行で拒否された C2 の 3 局・3 件を保存記録で照合した（欠け・矛盾 0。どれも手札からの通常の使用で、費用は回収の決定の前に受理・確定していた。check は空の答えを通し、submit が ER9 で拒否し、どの見る人の観測も変わらず、2 枚で答え直して受理・対戦は最後まで進んだ。対戦を終えた停止ではない）。推奨は B（明示した開発用の集合だけで 0 枚を受理し、費用はもどさずに使い終える。取り消しではない。初回は手札からの使用と再録の版だけ。回収の決定ごとに受理される答えが 1 つ増える）: [ER9 のエネルギー回収の 0 枚の規約の設計](er9-energy-retrieval-zero-design.md)
- v0.195（2026-11-21）: エネルギー回収の 0 枚の答えのプレイ用の続行規約 `PC-ENERGY-RETRIEVAL-ZERO@1` と開発用の部分的な集合 `CS-KYUURA-PLAY-TR4@1`（TR3@1 の 23 規約 + 1。利用者が設計の案 B を採用）。手札から通常に使ったエネルギー回収（再録の版を含む）の回収の答えが空なら、受理して使い終える（費用はもどさない・手札に加えない・このカードは持ち主のトラッシュ・同じ番の MAIN。ログは `convention_applied`（`player`・`available`）と `discard_trainer`、`retrieve_energy` なし）。経路は状態の `TrainerInUse` の `user`・`via`・`trainer_stack` とこの使用の出来事で決め、錯乱ジム・サイキックコントロール・［ちえくらべ］を聞いた使用は ER9 のまま（リムーブ禁止ジムはエネルギー回収に条件を加えないので、場にあっても通常の使用。設計の訂正）。候補・入力・check は変えていない。厳密側・既存の集合・既定の集合・照合値は変えていない。受理した 0 枚は judge で expected、厳密側の ER9 は規則 6 の known_stop のまま、旧記録の判定も同じ。台帳・設計案に採用の記録を入れた。配布の確かめの固定コミットは `fafbb83`。GUI の追従・比較対戦は別の単位: [docs/play-convention-tr4-v0.195.md](play-convention-tr4-v0.195.md)
- ER9 の規約採用の前後の比較のバッチの計画（2026-11-21。計画と下書きだけ・確定計画・キャッシュ・対戦は次の単位）: 0.195.0（固定 `fafbb83`）で TR3@1 と TR4@1 の 2 計画、C2 と同じ固定デッキ v2・rules-v2・deep・単局の上限・観測と prestop、seed 9007〜9012 を意図して再使用（seed ごとに TR3→TR4 の 6 組・12 局）。最初の分岐の対応づけ（action_sequence）・対応した 0 枚の答えの 7 条件・TR3 の拒否と TR4 の受理の期待と記録・組の分類・予算（計画ごと 900 秒・1,024 MiB、全体 1,800／3,600 秒・1,024 MiB）・停止の条件: [docs/er9-tr4-compare-batch-plan.md](er9-tr4-compare-batch-plan.md)
- ER9 の TR3／TR4 比較のバッチの実行（2026-11-21。0.195.0 の固定 `fafbb83`。文書だけの記録・製品のコードは変えていない）: seed 9007〜9012・seed ごとに TR3→TR4 の 12 局をすべて完了（打ち切りなし）。MATCHED 3・NO_TARGET 3・ほかの分類 0。MATCHED の 3 組で、同じ状況の通常の手札使用の 0 枚の答えが TR3 では ER9 の拒否（決定待ち・known_stop。2 枚で答え直して受理）、TR4 では受理（決定が閉じ同じ番へ・convention_applied と discard_trainer が 1 つずつ・retrieve_energy なし・費用はトラッシュのまま・手札は同じ・expected）に変わることを記録で確かめた。道具 59.409 秒・外側 303.896 秒・証跡 111.4 MB: [docs/er9-tr4-compare-batch-plan.md](er9-tr4-compare-batch-plan.md) 6 章
- ER10: トラッシュに回収できる基本エネルギーがないときのエネルギー回収の照合と設計（2026-11-21。設計だけ・未採用・未実装。規約・コード・版は変えていない）: TR3 の本実行の候補全体の除外 17 件・取得した入力の選択肢の除外 7 件を保存記録で照合し、24 件とも当時のソースと本人の観測で ER10 に対応づけた（静的な照合。欠け・矛盾 0）。2 つの階層に共通の局面はなく、和は 24 局面・4 局（C2）。ER10 の実測の拒否・停止は 0。24 局面ともほかの操作が受理された。使えないとする規約（B）は実行できる手を増やさず表示だけが変わる。対象がなくても使えるとする規約（C）だけが手を増やす（記録の選択肢 28 個）が、効果は手札 1 枚のトラッシュだけで、費用・決定・ログ・経路を規約で決めることになる。推奨は現状維持: [ER10 のエネルギー回収の対象なしの設計](er10-energy-retrieval-without-target-design.md)
- H4: ワザのエネルギーの回収（ゴースの［エナジーへんかん］）で 0 枚と答えたときの続行規約の照合と設計（2026-11-21。設計だけ・未採用・未実装。規約・コード・judge・版は変えていない）: TR3 の先行の 4 拒否と本実行の 1 拒否を保存記録で照合した（2 局・5 局面・5 つの決定。先行の 4 件は同じ決定への再試行ではなく、4 回の別のワザの宣言の決定。どれもバトル場の PMCG3-029 自身のワザで、［ゆびをふる］などのコピーの経路は記録に 0。check は空の答えを通し、submit が H4 で拒否し、観測は変わらず、5 件とも同じ決定に 1 枚以上で答え直して受理・2 局とも game_over。judge は規則 10 で known_stop）。推奨は限定規約の採用候補 B（明示した新しい集合だけで 0 枚を受理し、手札に加えずに自分への 10 ダメージへ進む。続きは既存の H5 と同じ道。回収の決定ごとに受理される答えが 1 つ増える。元のワザとコピーの経路は同じ要素なので同じ規約）: [H4 のエナジーへんかんの 0 枚の規約の設計](h4-recover-zero-design.md)
- v0.196（2026-11-21）: エナジーへんかんの 0 枚の答えのプレイ用の続行規約 `PC-ENERGY-CONVERSION-ZERO@1` と開発用の部分的な集合 `CS-KYUURA-PLAY-TR6@1`（TR4@1 の 24 規約 + 1。利用者が設計の案 B を採用。TR5 は ER10 の案の名前なので使わない）。ゴース（PMCG3-029）自身の［エナジーへんかん］と、ピッピ・ピクシーの［ゆびをふる］で相手のゴース自身のワザを使う経路で、回収の答えが空なら受理して何も手札に加えずに自分への 10 ダメージへ進む（`convention_applied`（`player`・`available`）を 1 回・`recover_energy` なし・きぜつの確かめと番の進行は既存の処理）。経路は状態の値で決め、メタモンの［へんしん］・ほかのコピーは H4 のまま。候補・入力・check・1 枚以上・H5 は変えていない。厳密側・既存の集合・既定の集合・照合値は変えていない。受理した 0 枚は judge で expected、厳密側の H4 は規則 10 の known_stop。保存済みの TR3 の 5 件は記録時のソースで known_stop のまま（今のエンジンでの当て直しは R11 で undetermined。基点 0.195.0 からで、judge は緩めていない）。配布の確かめの固定コミットは `7f7712a`。GUI の追従・比較対戦は別の単位: [docs/play-convention-tr6-v0.196.md](play-convention-tr6-v0.196.md)
- H4 の TR4／TR6 比較対戦（2026-11-21。0.196.0 の固定 `7f7712a`。文書だけの記録・製品のコードは変えていない）: 旧 TR3 で H4 が出た C3 の 2 局（先行 `-p3` g001 の seed 9006・本実行 `-m3` g003 の seed 9009）を、規約集合だけを変えて TR4@1 → TR6@1 の順に 4 局すべて完了（打ち切りなし・2 計画とも completed）。2 組とも MATCHED（最初の分岐はゴース自身の［エナジーへんかん］の 0 枚の答え）。TR4 は H4 の拒否（回答待ち・観測と更新の変化なし・known_stop。送った答え直し 5 件は受理・送らなかった同じ答え 12）、TR6 は受理（`convention_applied` 1 回 → 自分に 10 → 番の終わり・`recover_energy` なし・手札とトラッシュは同じ・expected）。分岐のあとの結果は参考: [docs/history/h4-tr4-tr6-comparison.md](history/h4-tr4-tr6-comparison.md)
- 0.196.0・TR6 の新しい seed で残る未裁定を測るバッチの計画（2026-11-22。計画だけ・未実行。製品のコード・規約・judge・GUI・版は変えていない）: `CS-KYUURA-PLAY-TR6@1` を明示し、TR3 の本実行と同じ 4 条件（C1〜C4）で先行 4 局（seed 9013）と本実行 最大 24 局（9014〜9019）。実行の候補は配布の固定 `7f7712a`、予算は TR3 の監査の上限を引き継ぐ。集計は局の終了・途中の拒否・候補と選択肢の除外・規約による受理と使用不可の 4 項目: [docs/history/tr6-unresolved-batch-plan.md](history/tr6-unresolved-batch-plan.md)
- TR6 の監査の 8 計画の固定と先行の 4 局（2026-11-22。製品のコード・規約・judge・GUI・版は変えていない）: `7f7712a` で 8 計画を固定し、seed 9013 の先行 4 局（C1〜C4）を実行。4 局とも `game_over`・拒否 0・ER9・H4 の 0 枚の答えは未出現で、P-1〜P-8 が成立し本実行へ進めると判定。本実行の 24 局は未着手: [docs/history/tr6-unresolved-batch-plan.md](history/tr6-unresolved-batch-plan.md) 12 章
- TR6 の監査の本実行（2026-11-22。製品のコード・規約・judge・GUI・版は変えていない）: 15 局を着手・完了（`game_over` 14・`no_progress` 1）。C3・seed 9017 の局で `UNRESOLVED_EVADED_EFFECT_COIN`（T19b）の拒否のあと `no_progress` になり、停止方針でバッチが止まって 9 局は未着手。ER9 の規約の受理 2・H4 の受理 9・残った拒否 0。次の調査候補は T19b・きずぐすりの対象・ER10: [docs/history/tr6-unresolved-batch-plan.md](history/tr6-unresolved-batch-plan.md) 13 章
- T19b: 「とうめい」で受けないと決まったあとのワザのコイン（停止の照合と続行規約の設計。2026-11-22。設計だけ・未採用・未実装。製品のコード・規約・方策・judge・GUI・版は変えていない）: TR6 の本実行 C3・seed 9017 の拒否 1 件・同じ入力の抑止 63 回・`no_progress`・judge の `undetermined`・m3 の停止方針を保存記録で分けて照合した。この局面ではダメージ・特殊状態・番の進行は史料で決まり、決まらないのは「おもて」の枝のワザのコインを投げるかだけ。推奨は T19b の 3 つの型の特殊状態の要素の経路に限った続行規約の採用候補（新しい開発用の集合だけ）と、最小の構築盤面 S1〜S9: [docs/t19b-evaded-effect-coin-design.md](t19b-evaded-effect-coin-design.md)
- v0.197（2026-11-22。0.197.0）: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインのプレイ用の続行規約 `PC-T19B-NULLIFIED-STATUS-COIN@1` と開発用の集合 `CS-KYUURA-PLAY-TR7@1`（TR6@1 の 25 規約 + 1）。`ConfuseOnHeads`・`PoisonOnHeads`・`ParalyzeOnHeads` の元のワザの特殊状態の要素で、ワザを使った側がコインを 1 回投げ、結果を使わずに続ける（`convention_applied` 1 件）。厳密側・既存の集合・ほかの T19b の箇所は T19b のまま。構築盤面 S1〜S9・judge は `expected`・配布の確かめ（固定 `bca9623`）。通常の対戦での到達・完走は未確認: [docs/play-convention-tr7-v0.197.md](play-convention-tr7-v0.197.md)
- v0.198（2026-11-23。0.198.0）: ラッキースタジアムの別の個体の同じ番の使用のプレイ用の続行規約 `PC-LUCKY-STADIUM-REPLACEMENT@1` と開発用の集合 `CS-KYUURA-PLAY-TR8@1`（TR7@1 の 26 規約 + 1）。RS1 を事例 `#lucky-once-stated-replacement`・`#other` に分け、前者だけを受理する（`convention_applied` 1 件。`used_cards` は版だけ）。検証表 V1〜V13・非公開の移動の双子・judge は `expected`・配布の確かめ（固定 `a358378`）。通常の対戦での到達・選択は未確認: [docs/play-convention-tr8-v0.198.md](play-convention-tr8-v0.198.md)
- v0.199（2026-11-27。0.199.0）: ミュウツー（PR1-022）の［エナジーコントロール］で、相手の場についているレインボーエネルギーを特殊エネルギーカードとして選べるものから外した（「特殊エネルギー以外」。カード文面とカード分類に基づく実装解釈。当時の直接裁定は未確認）。旧 seed 9083 相当の盤面（相手の場は無色2個エネルギーとレインボーエネルギーだけ）は、RB3 の宣言の拒否から、宣言の受理と「おもて」でも決定・付け替えなしに変わった。基本エネルギーとの共存では基本だけが選べ、実際に付け替わる。同じ停止コードを使うほかの処理（レインボーウェーブ・じりょくせんなど）は変えていない。behavior_digest が変わった。配布の確かめの固定コミットは `3d1f3ba`。詳細: [v0.199](energy-control-rainbow-v0.199.md)
- v0.200（2026-11-28。0.200.0）: カメックス（PMCG1-032）の［ハイドロポンプ］で、場で「水」を供給するレインボーエネルギーを「水」エネルギーとして数える（追加のダメージだけ。カード文面と既存のルールに基づく実装解釈。当時の直接裁定は未確認）。検証用 AI の試験の方策 `rules-v10`（道具の版 21。［エナジートランス］の費用評価を基本エネルギーの移動だけでも行う）。seed 9094 の通常の対戦で、0.199.0 が RB1 で拒否した宣言が受理された（[v0.200](hydro-pump-rainbow-rules-v10-v0.200.md)）
- v0.201（2026-11-28。0.201.0）: 「コインを投げて「おもて」なら、N ダメージを追加する」ワザ（でんこうせっかなど）を、ダメージだけを無効にする効果（からにこもる・かたまる）のある相手に使うとき、コインを投げて結果のダメージに無効を当てる（`UNRESOLVED_PREVENTED_COIN_DAMAGE` で止めない。カード文面と既存のルールに基づく実装解釈。バリアーとほかのコインのダメージは止まるまま）。seed 9092 の通常の対戦で、0.200.0 が拒否した宣言が受理された（[v0.201](quick-attack-prevented-coin-v0.201.md)）
- v0.202（2026-11-28。0.202.0）: 「コインを N 枚投げ、「おもて」の数×M のダメージ」のワザ（いしなげ・みだれづき・ダブルニードル・はなびらのまいなど。CoinFlipDamage 85・CoinFlipDamageThenSelfConfuse 2）を、ダメージだけを無効にする効果（からにこもる・かたまる）のある相手に使うとき、コインを投げて結果のダメージに無効を当てる（`UNRESOLVED_PREVENTED_COIN_DAMAGE` で止めない。解決の基盤と登録の側の判定をそろえた。カード文面と既存のルールに基づく実装解釈）。v0.13 の参照データは変えず、比べる側に呼び出しごとの規約の変更の登録（26）を加えた。固定の対戦のテスト 3 つの期待を作り直した。seed 9098 の通常の対戦で、0.201.0 が拒否した宣言が受理された（[v0.202](coin-times-prevented-damage-v0.202.md)）
- v0.203（2026-11-28。0.203.0）: きあいのハチマキのついたポケモンが相手のワザのダメージで残りHPがなくなり、同じワザのあとの処理にそのポケモンをマヒにするかを決めるコインがあるとき（ゼニガメの［あわ］など）、残りHPがなくなった時点でハチマキのコインを投げる（「おもて」なら残りHP 10 で処理を続け、「うら」ならマヒのコインを投げずにきぜつ。カード文面の「残りHPがなくなったとき」に沿った実装解釈）。あとのダメージ・ダメージカウンター・ほかの効果・KS1 は FB1・KS1 で止まるまま。seed 9099 の通常の対戦で、0.201.0 が拒否した宣言が受理された（[v0.203](focus-band-paralysis-coin-v0.203.md)）
- v0.204（2026-11-28。0.204.0）: バリアーの相手に、ダメージのあとに相手の特殊状態を決めるコインのワザ（まきつく・どくばりなど。ParalyzeOnHeads 95・ConfuseOnHeads 31・PoisonOnHeads 30・DamageThenSleepOnHeads 7）を使うとき、宣言を受け付けてコインを 1 回投げ、バリアーがダメージと特殊状態を無効にする（HC3 で止めない。「ワザをうけない」を、ワザを受けるポケモンへの処理に当てた実装解釈）。コインでダメージの量・成否を決めるワザ、ダメージのない効果のコイン、自分への効果を含むワザ、バリアーでない効果を無効にする効果は止まるまま。seed 9110 の通常の対戦で、0.203.0 が拒否した宣言が受理された（[v0.204](barrier-effect-coin-v0.204.md)）
- v0.205（2026-11-28。0.205.0）: バリアーの相手に、相手の対戦ポケモンへのダメージだけで終わるコインのダメージのワザ（CoinBonusDamage 63・CoinFlipDamage 85・UserSimplifiedCoinBonusDamage 2。でんこうせっか・いしなげなど）を使うとき、宣言を受け付けてコインを通常どおり投げ、バリアーがダメージを無効にする（UNRESOLVED_PREVENTED_COIN_DAMAGE で止めない。v0.204 のまきつくと同じ、カード文面に基づく読み方）。自分への効果を含むワザ・成否のコイン・マジックダーツ・たまなげMAX・バリアーでない無効は止まるまま。構築盤面で確認（[v0.205](barrier-coin-damage-v0.205.md)）
- v0.206（2026-11-29。0.206.0）: バリアーの相手に、登録でダメージのない、コインで相手の対戦ポケモンへの特殊状態だけを決めるワザ（なめる ES1-030・QSG-042・うたう・さいみんガスなど。ParalyzeOnHeadsWithoutDamage 6・SleepOnHeadsWithoutDamage 8・ConfuseOnHeadsWithoutDamage 12・PoisonOnHeadsWithoutDamage 1）を使うとき、宣言を受け付けてコインを 1 回投げ、表裏どちらでも効果を与えずに番を進める（HC3 で止めない。v0.204 のまきつくと同じ、カード文面に基づく処理）。くさいガス・自分や別のポケモンへの効果を含むワザ・成否のコイン・バリアーでない無効は止まるまま。構築盤面で確認（[v0.206](barrier-effect-only-coin-v0.206.md)）
- v0.207（2026-11-29。0.207.0）: バリアーの相手に、「おもて」と「うら」で効果の違うコインのワザ（くさいガス PMCG1-006・PR1-086 など。DamageThenStatusByCoin 9・DamageThenPoisonOrConfuse 4・StatusByCoinWithoutDamage 4・DamageThenPoisonOrParalyze 2）を使うとき、宣言を受け付けてコインを 1 回投げ、選ばれた枝の効果と対象へのダメージをバリアーで防いで番を進める（HC3 で止めない。v0.204〜v0.206 と同じ、カード文面に基づく処理）。自分や別のポケモンへの効果を含むワザ・成否のコイン・バリアーでない無効は止まるまま。構築盤面で確認（[v0.207](barrier-either-status-coin-v0.207.md)）
- v0.208（2026-11-29。0.208.0）: バリアーの相手に、サカキのニドリーナ（PMCG6-012）のどくばりタックル（30・自分にも 20・「おもて」ならどく。DamageAndSelfDamageThenPoisonOnHeads 1）を使うとき、宣言を受け付け、文面の順（相手へのダメージ → 自分に 20 → コイン → どく）で処理する。バリアーは相手へのダメージとどくを防ぎ、相手へのダメージを条件にしない自分への 20 は与える（自分へのダメージできぜつすれば既存のきぜつの処理へ。HC3 で止めない。v0.204〜v0.207 と同じ、カード文面に基づく処理）。相手へのダメージを条件にする自分への効果（ねころぶ）・ふしぎなほのお・成否のコイン・バリアーでない無効は止まるまま。構築盤面で確認（[v0.208](barrier-self-damage-coin-v0.208.md)）
- v0.209（2026-11-29。0.209.0）: バリアーの相手に、ひかるミュウ（PRN-044）のふしぎなほのお（自分の炎エネルギー 1 枚をトラッシュ・20・「おもて」ならこんらん・「うら」ならねむり。DiscardEnergyThenCoinConfuseElseSleep 1）を使うとき、宣言を受け付け、登録の順（トラッシュ → 相手へのダメージ → コイン 1 回 → 特殊状態）で処理する。トラッシュは相手への処理を条件にしないので文面どおり行い、バリアーは相手へのダメージと特殊状態を防ぐ（HC3 で止めない。v0.204〜v0.208 と同じ、カード文面に基づく処理）。ねころぶ・ほねこんぼう・成否のコイン・バリアーでない無効は止まるまま。構築盤面で確認（[v0.209](barrier-own-energy-discard-coin-v0.209.md)）
- v0.210（2026-11-29。0.210.0）: バリアーの相手に、ガラガラ（ES2-025）のほねこんぼう（ほねカウンターがのっている時だけ使える・50・ほねカウンターを 1 つ取りのぞく・「おもて」ならマヒ。DamageThenRemoveOwnMarkerParalyzeOnHeads 1）を使うとき、宣言を受け付け、登録の順（相手へのダメージ → 取りのぞき → コイン 1 回 → マヒ）で処理する。取りのぞきは使用者側の処理で文面どおり行い、バリアーは相手へのダメージとマヒを防ぐ（HC3 で止めない。v0.204〜v0.209 と同じ、カード文面に基づく処理）。ほねカウンターがなければ使えないまま。ニュートラルシールドの HC3・ねころぶ・ほかの形のバリアーの HC3 は止まるまま。構築盤面で確認（[v0.210](barrier-bone-club-coin-v0.210.md)）
- v0.211（2026-11-29。0.211.0）: v0.210 の走査で、バリアーの相手に HC3 で止まる、たねポケモンの 11 のワザを分類した。v0.204〜v0.210 と同じ解釈で決まる 2 つの型を受理にした。特別などくのコイン（Status.barrier_effect_coin_path。4 登録）と、ワザ全体のコインで、ほかの要素が相手の対戦ポケモンへのダメージ（目安の数字・このコインの追加）と特殊状態だけのワザ（Coin.barrier_whole_coin_path → void_coin_question の allow_barrier。15 登録）で、コインを投げ、バリアーがダメージと効果を防ぐ（カード文面に基づく処理）。成否のコイン（FailOnTails）と、コインで入れ替えて新しい対戦ポケモンをどくにするベトベトハンドは、ルールの問い・別の対象として HC3 のまま。たね 191 の走査は HC3 11 → 4、進化を含む 320 の走査は HC3 29 → 11（変わったのは HC3 → 受理の 18 と、走査の外のオムスター）。構築盤面と走査で確認（[v0.211](barrier-remaining-hc3-v0.211.md)）
- v0.212（2026-11-29。0.212.0）: バリアーの相手に、クロバット（neo3-006）のクロスアタック（4 枚・「おもて」の数 × 20・2 枚以上でこんらん）と、やさしいサンダース（neo4-043）のサンダーニードル（3 枚・「おもて」の数 × 20・2 枚以上でマヒ）を使うとき、宣言を受け付け、コインをすべて投げ、バリアーがダメージと特殊状態を防いで番を進める（HC3 で止めない。v0.204〜v0.211 と同じ、カード文面に基づく処理）。v0.211 のワザ全体のコインの経路で、ダメージの値 HeadsOfCoin も許した（当てはまる登録は 2）。進化を含む 320 の走査は HC3 11 → 9（変わったのは対象の 2 つだけ）。構築盤面と走査で確認（[v0.212](barrier-coin-count-status-v0.212.md)）
- v0.213（2026-11-29。0.213.0）: バリアーの相手に、わるいアリアドス（neo4-011）のどくしばり（30・どく・この要素のコインの「おもて」で次の相手の番の終わりまでバトル場をはなれられない）、わるいオクタン（neo4-037）のしめつづける（20・ワザ全体のコインの「おもて」でマヒ、「うら」で次の相手の番のにげるエネルギー +1）、わるいゴースト（neo4-055）のとりかこむ（20・「おもて」でねむり、「うら」で次の相手の番ににげることができない）を使うとき、宣言を受け付け、コインを投げ、バリアーがダメージ・特殊状態・移動の禁止を防いで番を進める（相手は次の番に「にげる」できる。HC3 で止めない。v0.204〜v0.212 と同じ、カード文面に基づく処理）。OpponentPeriodLock.barrier_effect_coin_path（移動の禁止だけ）と、ワザ全体のコインの経路のにげるの効果。320 の走査の外の同じ形（からまるいと 2 版・からみつく・クモのす）も受理。ワザの禁止（こおりつかせる・にらみつける）は HC3 のまま。320 の走査は HC3 9 → 6（変わったのは対象の 3 つだけ）。構築盤面と走査で確認（[v0.213](barrier-retreat-lock-coin-v0.213.md)）
- v0.214（2026-11-29。0.214.0）: バリアーの相手に、コインでワザの成否を決める 5 つのワザ（カスミのシェルダー GD2-006・パルシェン PMCG3-018 のからではさむ、ビードル neo2-002 のとげでつつく、コイル neo2-043 のでんじほう（2 枚）、リングマ neo2-051 のヘッドプレス）を使うとき、宣言を受け付けて通常どおりコインを投げる。失敗の面ならワザは文面どおり失敗し、成功の面ならバリアーがダメージと特殊状態を防いで番を進める（HC3 で止めない。v0.204〜v0.213 と同じ、カード文面に基づく処理）。FailOnTails.barrier_failure_coin_path（成否のコインの 53 登録のうち、この 5 つだけ）。ダメージだけの成否のコイン（ゴッドバードなど。UNRESOLVED_PREVENTED_COIN_DAMAGE）とベトベトハンドは止まるまま。320 の走査は HC3 6 → 1。構築盤面と走査で確認（[v0.214](barrier-failure-coin-v0.214.md)）
- v0.215（2026-11-29。0.215.0）: バリアーの相手に、キョウのベトベター（PMCG6-007）のベトベトハンド（「おもて」なら、ワザを使ったプレイヤーが相手の控えを選んで入れ替え、新しい対戦ポケモンをどく）を使うとき、宣言を受け付けて通常どおりコインを投げる。「おもて」でもバリアーが入れ替えを防ぐので入れ替えの決定を出さず、新しく出たポケモンがいないので場に残ったポケモンをどくにしないで番を進める（HC3 で止めない。カード文面に基づく処理）。ForceSwitch.barrier_effect_coin_path（入れ替えの 39 登録のうち、これだけ）。控えがいなければ今までどおりコインを投げない。コインが入れ替えだけを決めるワザ（ほえる・ゆうわく・いかくこうげき）・ワザ全体のコインの入れ替え（ふんだりけったり・クリスタルウェーブ・すくいなげ）は HC3 のまま。320・191 の走査の HC3 は 0。構築盤面と走査で確認（[v0.215](barrier-switch-coin-v0.215.md)）
- v0.216（2026-11-30。0.216.0）: バリアーの相手に、コインで相手の対戦ポケモンを入れ替える残りの 7 つのワザ（ブルー neo1-061 のほえる、わるいペルシアン PMCG4-048・PR1-019 のゆうわく、アーボック PMCG3-004 のいかくこうげき、ケンタロス ES3-034 のふんだりけったり、スイクン PF3-006 のクリスタルウェーブ、わるいドンファン neo4-078 のすくいなげ）を使うとき、宣言を受け付けて通常どおりコインを投げる。入れ替えになる面でもバリアーが入れ替え（すくいなげの「おもて」は手札にもどす効果、いかくこうげき・ふんだりけったり・クリスタルウェーブはダメージも）を防ぐので、入れ替えの決定を出さず、相手の対戦ポケモンをそのままにして番を進める（HC3 で止めない。カード文面に基づく処理）。ForceSwitch.barrier_effect_coin_path と Coin.barrier_whole_coin_path（_whole_coin_barrier_move）を広げた。入れ替えの 39 登録の HC3 は 7 → 0、ワザ全体のコインの 110 登録で変わったのは 3 つだけ。控えがいないときは今までどおり。HC3 の拒否の巻き戻しのテストの例は、ミュウのニュートラルシールドへのゆうわくにした。構築盤面と走査で確認（[v0.216](barrier-forced-switch-coin-v0.216.md)）
- v0.217（2026-11-30。0.217.0）: バリアーの相手に、コインでワザの禁止を決めるワザ（イノムー neo1-032 のこおりつかせる、にらみつけるの 7 登録、同じ形のしっぽをふるの 6 登録・ナツメのスリープ PMCG6-045 のあんじをかける・コンパン ES3-004 のかなしばり）と、ワザ全体のコインで相手への処理だけを決める 5 つ（イトマル neo1-004 のこわいかお、クサイハナ neo1-008 のねばるみつ、ナツメのゲンガー PMCG6-054 のやみのこえ、ネイティオ neo2-024 のエナジーサイクル、デリバード neo3-050 のプレゼント）を使うとき、宣言を受け付けて通常どおりコインを投げ、バリアーがダメージ・禁止・山札にもどす・つけ替え・回復を防いで番を進める（HC3 で止めない。選ぶ決定も出さない。カード文面に基づく処理）。_barrier_lock_coin_path と Coin.barrier_whole_coin_path（_whole_coin_barrier_move）。ワザの禁止の 23 登録の HC3 は 17 → 0、110 登録は HC3 7 → 2、すべてのワザ 1,758 で変わったのは対象の 21 だけ。バリアーなしの禁止の期間・解除は今までどおり。ペイント（色を選ぶ）・ミラクルリーフ（特殊状態を選ぶ・相手のエネルギーの数のコイン）は HC3 のまま。構築盤面と走査で確認（[v0.217](barrier-attack-lock-coin-v0.217.md)）
- v0.218（2026-11-30。0.218.0）: バリアーの相手に、ドーブル PRN-029 のペイントとひかるセレビィ neo4-013 のミラクルリーフを使うとき、通常どおりコインを投げ（ミラクルリーフは守られた相手についているエネルギーの個数ぶん。0 個なら投げない）、「おもて」の面ではバリアーが色マーカー・特殊状態を防ぐ。選ぶ色・特殊状態は相手への効果の内容だけを決めるので、選ぶ決定を出さない（仮の色・特殊状態を作らない。`voided_before_choice`・`ChooseColor.marker_only`・新しい要素 `chosen_condition`）。バリアーなしは今までどおり選んだ色・特殊状態を与える。110 登録は HC3 2 → 0、すべてのワザ 1,758 は HC3 30 → 28 で変わったのは対象の 2 だけ。この要素のコインで特殊状態を選ぶミラクルかふん・ミラクルりんぷん・デルタビームは HC3 のまま。構築盤面と走査で確認（[v0.218](barrier-chosen-effect-coin-v0.218.md)）
- v0.219（2026-11-30。0.219.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、この要素のコインで特殊状態を選ぶエリカのクサイハナ PMCG5-009 のミラクルかふん・バタフリー neo2-009 のミラクルりんぷん・ポリゴン2 neo3-051 のデルタビームを使うとき、ダメージ（バリアーが防ぐ）のあとにコインを 1 枚投げ、「おもて」でもバリアーが特殊状態を防ぎ、選ぶ決定を出さない（v0.217 の `_barrier_lock_coin_path` を `ChosenStatus` のこの要素のコインの前の確かめに当て、v0.218 の `voided_before_choice` を再利用）。守られていなければ今までどおり。ニュートラルシールドは HC3 のまま。すべてのワザ 1,758 は HC3 28 → 25 で変わったのは対象の 3 だけ、110 登録は変わらない。構築盤面と走査で確認（[v0.219](barrier-element-coin-chosen-status-v0.219.md)）
- v0.220（2026-11-30。0.220.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、この要素のコインで次の相手の番の「にげる」を禁止するイワーク ES2-024・QSG-037 のいわふうじ・ウツボット PMCG2-016 のようかいえき・ナツメのルージュラ PMCG6-052 のだきつくと、エネルギーカードをつけることを禁止するカスミのメノクラゲ PMCG5-030・PR1-048 のクリスタルビームを使うとき、ダメージ（バリアーが防ぐ）のあとにコインを 1 枚投げ、「おもて」でもバリアーが禁止を防ぐ（v0.217 の `_barrier_lock_coin_path` を `OpponentRetreatLock`・`_opponent_lock` のこの要素のコインの前の確かめに当てた）。発動はコインの「おもて」だけで、対象は受けた相手の対戦ポケモンだけ。守られていなければ今までどおり（次の相手の番の終わり・ベンチにもどると消える）。ニュートラルシールドは HC3 のまま。すべてのワザ 1,758 は HC3 25 → 19 で変わったのは対象の 6 だけ、110 登録は変わらない。構築盤面と走査で確認（[v0.220](barrier-element-coin-move-lock-v0.220.md)）
- v0.221（2026-11-30。0.221.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、ダメージのあとのこの要素のコインで相手の対戦ポケモンのエネルギーカードを 1 枚トラッシュする 8 登録（ウツドン ES3-006 のようかい・ミュウツー ES3-026 のサイコブラスト・マチスのコイル GD3-004・PMCG5-039 のはかいでんぱ・ケーシィ NIP2X-003 とナツメのコンパン PMCG6-006 のはかいビーム・カスミのニョロゾ PMCG5-029 のはかいのうず・わるいオーダイル neo4-039 のはかいのいちげき）を使うとき、ダメージ（バリアーが防ぐ）のあとにコインを 1 枚投げ、「おもて」でもトラッシュするカードを選ぶ決定を出さずにバリアーが防ぐ（`DiscardOpponentEnergy.barrier_coin_path`。相手の対戦ポケモンだけ・選んだ個体なし・v0.217 の `_barrier_lock_coin_path`）。エネルギーカードがない・ダメージできぜつならコインを投げないのは今までどおり。守られていなければ今までどおり（選んだカード 1 枚だけをトラッシュ。特殊エネルギーも 1 枚）。ニュートラルシールドは HC3 のまま。すべてのワザ 1,758 は HC3 19 → 11 で変わったのは対象の 8 だけ、110 登録は変わらない。構築盤面と走査で確認（[v0.221](barrier-opponent-energy-discard-coin-v0.221.md)）
- v0.222（2026-11-30。0.222.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、この要素のコインで相手の対戦ポケモンにマーカーをのせる 2 登録（ルージュラ PR1-035 のあくまののろい・マグマラシ neo1-020 のやきこがす）を使うとき、コイン（やきこがすはダメージ（バリアーが防ぐ）のあと）を 1 枚投げ、「おもて」でもバリアーがマーカーを防ぐ（`PlaceMarker.barrier_coin_path`。相手の対戦ポケモン・選んだ個体／数の上限／色なし・v0.217 の `_barrier_lock_coin_path`）。マーカーはのらないので、のろいマーカーの弱点 ×4・くろこげマーカーのポケモンチェックのコインは起こらない。すでにのっているマーカーとその効果は変えない（やきこがすはのっていればコインを投げない）。守られていなければ今までどおり（進化で取りのぞく）。ニュートラルシールドは HC3 のまま。すべてのワザ 1,758 は HC3 11 → 9 で変わったのは対象の 2 だけ、110 登録は変わらない。構築盤面と走査で確認（[v0.222](barrier-marker-coin-v0.222.md)）
- v0.223（2026-12-01。0.223.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、ダメージのあとのこの要素のコインで「以後、ワザを使うときにコインを投げ、「うら」なら失敗する」期限のない効果を与える 2 登録（カスミのタッツー PMCG5-024 のスミをかける・オクタン neo3-019 のオクタンほう）を使うとき、ダメージ（バリアーが防ぐ）のあとにコインを 1 枚投げ、「おもて」でもバリアーが効果を防ぐ（`OpponentAttackCheck` のこの要素のコインの前の確かめに v0.217 の `_barrier_lock_coin_path`）。効果はつかないので、相手が次にワザを使うときのコインはなく、ワザは通常どおり。すでに受けている効果は変えない（次のワザのコインはその 1 枚。AC13 にならない）。守られていなければ今までどおり（ワザのたびのコイン・ベンチにもどる・進化で消える）。ニュートラルシールドは HC3 のまま（オクタンほう）。すべてのワザ 1,758 は HC3 9 → 7 で変わったのは対象の 2 だけ、110 登録は変わらない。構築盤面と走査で確認（[v0.223](barrier-next-attack-coin-v0.223.md)）
- v0.224（2026-12-01。0.224.0）: 「ワザをうけない」相手（ミュウツーのバリアー・やさしいハクリュー neo4-093 のまもりのはどう。同じ AttackBarrier）に、0.223.0 で HC3 のまま残った 7 登録（カスミのゴルダック PMCG5-032 のスーパーデストロイ・ひかるギャラドス neo3-023 のやきつくす・ナツメのユンゲラー GD6-003・PMCG6-047 のライフダウン・ピジョン ES3-032 のツイスター・フシギソウ SI-008 のふしぎなかおり・セレビィ neo3-036 のサイキックダメージ）を使うとき、文面どおりにコインを投げ、守られた対戦ポケモンへの効果をバリアーが防ぐ（`_barrier_own_coin_path`・控え全員の `DiscardOpponentEnergy.barrier_coin_path`・`CoinEachPlayer` と `AllocateHeal.barrier_for_all`）。守られたポケモンだけに使う選択（捨てるエネルギーカード・回復の配分）は出さない。守られていない控えのトラッシュ、やきつくすの自分の炎エネルギーのトラッシュと控えへの 10、ふしぎなかおりのワザを使ったプレイヤーの回復は文面どおり。ニュートラルシールドは HC3 のまま。すべてのワザ 1,758 は HC3 7 → 0 で変わったのは対象の 7 だけ、110 登録は変わらない。ふしぎなかおりの、守られたポケモンと守られていないポケモンがいるときの配分の表（守られたポケモンも入る）は変えず、残る判断として記録。構築盤面と走査で確認（[v0.224](barrier-last-hc3-v0.224.md)）
- v0.225（2026-12-01。0.225.0）: フシギソウ SI-008 のふしぎなかおりで相手プレイヤーのコインが「おもて」のとき、相手の配分のとりのぞく先から、バリアー（バリアー・まもりのはどう。同じ AttackBarrier）で守られたポケモンを外す（`effects.heal_barrier_excluded` を、とりのぞく先を作る `AllocateHeal.targets` と決定の確かめが同じに使う）。表・上限・HZ1 の組は残りの先から作り、外したポケモンへの回復は決定の前にバリアーが防ぐ。0.224.0 の表の決定は受け付けない。先がどれも守られているとき・守りなし・ワザを使ったプレイヤーの配分・コインの数と順番・HC3 の判定・ニュートラルシールドは変えない。v0.224 で残る判断として記録した配分の表の件。すべてのワザ 1,758 は受理 1,606・HC3 0 のまま変わらない。構築盤面と走査で確認（[v0.225](heal-barrier-candidates-v0.225.md)）
- v0.226（2026-12-01。0.226.0）: フシギソウ SI-008 のふしぎなかおりを、やさしいカイリュー neo4-094 のひかりのはどう（AttackEffectGuard。次の相手の番、ワザによる「ダメージ以外の効果」を受けない）で守られたポケモンのいる相手に使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに 0.225.0 のバリアーと同じに扱う（`effects.heal_barrier_excluded` に AttackEffectGuard を足し、`AllocateHeal.barrier_for_all` が受ける無効を `programs.HEAL_EXCLUDED_VOIDS`（barrier・light_pulse）にする）。先がどれも守られていればコインを投げ、相手の「おもて」の回復は決定を出さずに防ぐ。混在なら守られていない先だけで表を作る。ほかの無効（ニュートラルシールドなど）・ひかりのはどうの相手へのほかのワザは変えない。［バリアー］の相手のすべてのワザ 1,758 は受理 1,606・HC3 0 のまま。構築盤面・走査と seed 9116 の 1 局で確認（[v0.226](heal-light-pulse-guard-v0.226.md)）
- v0.227（2026-12-01。0.227.0）: マチスのエレブー（PMCG5-041・GD3-010・PR1-040）の［たいでん］「自分のトラッシュに「雷」エネルギーカードがあれば、最大2枚を取り出して、自分につける。」を、条件に合うカードがあれば 1〜2 枚をつけ、なければ選択を出さずに解決すると読む（「あれば」は解決のときの条件、「最大2枚」は選べる枚数の上限。プレイ用のエンジンの実装解釈。当時の公式の裁定は未確認）。`programs.AttachFromDiscard` の `at_least_one`（決定の下限 1）と、決定の確かめ `AttachDiscardEnergyToSelf.decision_problems` の下限 1。空の答えは `INVALID_CHOICE_COUNT`（HC7 に当てない）。HC7 の残り 7 登録（エネルギーきゅうしゅう・しおまねき・せいちょう・ひざしをかえす）・「つけてよい」の 0 枚・枚数の決まったワザ・PC-UP-TO-ZERO は変えない。構築盤面・走査と seed 9115 の 1 局で確認（[v0.227](taiden-at-least-one-v0.227.md)）
- v0.228（2026-12-02。0.228.0）: やさしいカイリュー neo4-094 のひかりのはどう（AttackEffectGuard。次の相手の番、ワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)）で守られた相手に、ラフレシア SI-011 のさいあくかふん（30。「おもて」ならマヒ、「うら」ならこんらん）など、この要素のコインで相手の対戦ポケモンの特殊状態だけを決めるワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、コインを 1 回投げ、どちらの面の特殊状態もひかりのはどうが防ぐ（`programs.Status.light_pulse_effect_coin_path` と `prevented_effect_coin` の `allow_light_pulse`）。経路はほかの要素がない（特殊状態だけ）か、同じ相手への前の通常のダメージだけのもの。ダメージできぜつしたらコインを投げない順番は変えない。プレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手のすべてのワザ 1,758 は HC3 216 → 65 で、変わったのは同型の候補の 151 登録だけ（どれも受理）。［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。バリアー・ニュートラルシールド・ふしぎなかおりは変えない。構築盤面・走査と、0.227.0 で拒否の出た G118 対 L85 の 1 局（計画 vai-batch-lps-b1。同じ盤面で受理・game_over・再生一致）で確認（[v0.228](light-pulse-status-coin-v0.228.md)）
- v0.229（2026-12-02。0.229.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、ワザ全体のコインで相手の対戦ポケモンの複数の特殊状態を決めるワザ（ぜんしんばり GD1-004・りんぷん PMCG2-015・とつぜんどく PMCG6-002・しんけいどく PMCG6-018 / neo4-071・いやなかふん PRN-040・オーロラウェーブ neo3-021・フラッシュアイ neo4-098）を使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、コインを文面どおり投げ、発動した特殊状態（いやなかふんのコインによらない「どく」も）をひかりのはどうが防ぐ（`programs.Coin.light_pulse_whole_coin_path` と `void_coin_question` の `allow_light_pulse`）。経路は枚数の決まったワザ全体のコインで、ほかの要素が相手の対戦ポケモンへの通常のダメージ・特殊状態・マヒの再付与の確かめだけ、相手への特殊状態の要素が 2 つ以上のもの。きぜつしたときと守りのないときの順番は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。自分の「ねむり」のあるねころぶ（ES1-034・QSG-046）は HC3 のまま。ひかりのはどうの相手の 1,758 は HC3 65 → 57（変わったのは 8 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。ワザ全体のコインかコインによらない特殊状態の残る 5 登録（げんかくおんぱなど）は、コインがダメージ・ワザの成否に関わらないことを記録した（次の作業。[v0.229](light-pulse-multi-status-coin-v0.229.md)）
- v0.230（2026-12-02。0.230.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、コインで相手の対戦ポケモンへの効果を決める 5 つのワザ（キョウのベトベター PMCG6-007 のベトベトハンド・ナツメのモルフォン PMCG6-022 のげんかくおんぱ・わるいアリアドス neo4-011 のどくしばり・わるいオクタン neo4-037 のしめつづける・わるいゴースト neo4-055 のとりかこむ）を使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、文面のコインを投げ、対象への効果（特殊状態・入れ替え・バトル場をはなれられない・「にげる」のエネルギーの増加・「にげる」の禁止。コインによらないどくしばりの「どく」も）をひかりのはどうが防ぐ。ベトベトハンドは入れ替えが防がれたら決定を出さず、残ったポケモンも「どく」にしない（バリアーの v0.215 と同じ after_switch の扱い）。`programs.Coin.light_pulse_whole_coin_path` を特殊状態 1 つ以上とこのコインの面の「にげる」の効果に広げ、`OpponentPeriodLock.light_pulse_effect_coin_path`・`ForceSwitch.light_pulse_effect_coin_path` を加え、`effect_coin_questions` に `allow_light_pulse` を渡す。きぜつしたとき・守りのないとき・選ぶ側・控えのないときの処理は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 57 → 52（変わったのは 5 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。特殊状態のない移動の禁止・入れ替え（からまるいと・ほえるなど）とねころぶは HC3 のまま（[v0.230](light-pulse-whole-coin-effects-v0.230.md)）
- v0.231（2026-12-02。0.231.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、この要素のコインで相手の対戦ポケモンの移動の禁止か入れ替えだけを決め、ほかの要素が同じ相手への通常のダメージだけ（かダメージなし）の 12 登録のワザ（キャタピーのからまるいと ES1-002#1・QSG-002#1、モンジャラのからみつく ES2-004#0、アリアドスのクモのす neo1-011#0、イワークのいわふうじ ES2-024#1・QSG-037#1、ウツボットのようかいえき PMCG2-016#1、ナツメのルージュラのだきつく PMCG6-052#1、アーボックのいかくこうげき PMCG3-004#0、わるいペルシアンのゆうわく PMCG4-048#0・PR1-019#0、ブルーのほえる neo1-061#0）を使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、文面のコインを投げ、「おもて」でもバトル場をはなれられない効果・「にげる」の禁止・入れ替えをひかりのはどうが防ぐ（入れ替えの決定を出さない）。`OpponentPeriodLock.light_pulse_effect_coin_path` から特殊状態の条件を外し、`OpponentRetreatLock.light_pulse_effect_coin_path` を加え、`ForceSwitch.light_pulse_effect_coin_path` をほかの要素のない入れ替え・控えがいないと使えない入れ替え・前の通常のダメージのあとの入れ替えに広げた。きぜつしたとき・守りのないとき・選ぶ側・控えのないときの処理は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 52 → 40（変わったのは 12 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。ワザの禁止（こおりつかせる）・エネルギーをつける禁止（クリスタルビーム）・すくいなげ・ねころぶは HC3 のまま（[v0.231](light-pulse-move-lock-switch-coin-v0.231.md)）
- v0.232（2026-12-03。0.232.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、この要素のコインで相手の対戦ポケモンのワザの禁止かエネルギーカードをつける禁止だけを決め、ほかの要素が同じ相手への通常のダメージだけ（かダメージなし）の 15 登録のワザ（ニドラン♀・コラッタ・イーブイのしっぽをふる ES1-006#0・ES1-025#1・QSG-004#0・QSG-039#1・PMCG2-037#0、サイホーンのにらみつける PMCG2-030#0、ナツメのスリープのあんじをかける PMCG6-045#0、コンパンのかなしばり ES3-004#0、ワニノコ・ハッサムのにらみつける PRN-008#0・PRN-011#0・neo1-024#0・PRN-025#0、イノムーのこおりつかせる neo1-032#0、カスミのメノクラゲのクリスタルビーム PMCG5-030#0・PR1-048#0）を使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、文面のコインを投げ、「おもて」でも禁止をひかりのはどうが防ぐ（かなしばりはワザを選ぶ決定を出さない）。共通の `_light_pulse_lock_coin_path` を加え、`OpponentCannotAttack`・`OpponentAttackLock`・`OpponentAttackLockWhileSourceActive`・`OpponentAttachLock`（`_opponent_lock`）・`OpponentPeriodLock` のワザの禁止の `light_pulse_effect_coin_path` で使う。きぜつしたとき・守りのないときの禁止の内容・期間・消える契機と CB1（場のエネルギーのつけかえ）は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 40 → 25（変わったのは 15 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。それ以後ワザを使うときのコイン（スミをかける・オクタンほう）・ねころぶ・エネルギーのトラッシュなどは HC3 のまま（[v0.232](light-pulse-attack-attach-lock-coin-v0.232.md)）
- v0.233（2026-12-03。0.233.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、この要素のコインで、相手がそれ以後ワザを使うときにコインを投げさせる効果（カスミのタッツーのスミをかける PMCG5-024#0・オクタンのオクタンほう neo3-019#1。OpponentAttackCheck）か、相手の対戦ポケモンにのせるマーカー（ルージュラのあくまののろい PR1-035#0・マグマラシのやきこがす neo1-020#1。PlaceMarker）だけを決め、ほかの要素が同じ相手への通常のダメージだけ（かダメージなし）の 4 登録のワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、文面のコインを投げ、「おもて」でも効果・マーカーをひかりのはどうが防ぐ（次にワザを使うときのこの効果のコイン・のろいマーカーの ×4・ポケモンチェックのくろこげのコインは起こらない。すでにある効果・マーカーとその処理は変えない）。`OpponentAttackCheck`・`PlaceMarker` に `light_pulse_effect_coin_path`（v0.232 の `_light_pulse_lock_coin_path`。マーカーは v0.222 の `barrier_coin_path` と同じ形だけ）を加え、`allow_light_pulse` に渡す。きぜつしたとき・守りのないときの効果の期間・消える契機は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 25 → 21（変わったのは 4 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。相手のエネルギーのトラッシュ・選ぶ特殊状態・ダメージカウンター・ねころぶなどは HC3 のまま（[v0.233](light-pulse-attack-check-marker-coin-v0.233.md)）
- v0.234（2026-12-03。0.234.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、この要素のコインで相手のエネルギーカードのトラッシュを決める 6 登録（相手の対戦ポケモンだけ: ウツドンのようかい ES3-006#1・ミュウツーのサイコブラスト ES3-026#1・カスミのニョロゾのはかいのうず PMCG5-029#0・わるいオーダイルのはかいのいちげき neo4-039#0。相手の場のポケモン全員: カスミのゴルダックのスーパーデストロイ PMCG5-032#1・ひかるギャラドスのやきつくす neo3-023#1。DiscardOpponentEnergy）のワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージ（やきつくすは自分の炎エネルギーのトラッシュと控えへのダメージも）を通常どおり処理し、文面のコインを投げ、「おもて」でも守られたポケモンのトラッシュをひかりのはどうが防ぐ（選ぶ決定を出さず、エネルギーは残る。エネルギーのついた控えは今までどおり選んでトラッシュする）。`DiscardOpponentEnergy` に `light_pulse_effect_coin_path`（相手の対戦ポケモンだけなら v0.232 の `_light_pulse_lock_coin_path`、控え全員なら v0.224 のバリアーと同じ形の `_last_own_coin`）を加え、コインの前の確かめは真の経路ごとの守りだけを通す。同じ形のはかいでんぱ GD3-004#0・PMCG5-039#0・はかいビーム NIP2X-003#1・PMCG6-006#1 も同じ経路（走査では準備の番にきぜつするので現れない。盤面で確かめた）。きぜつ・エネルギーなし・タケシの保護でコインを投げないこと、選ぶ側・選べるカード・枚数、KEEP・とうめいの問いは変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 21 → 15（変わったのは 6 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。選ぶ特殊状態・ダメージカウンター・ねころぶなどは HC3 のまま（[v0.234](light-pulse-opponent-energy-discard-coin-v0.234.md)）
- v0.235（2026-12-03。0.235.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、コインで選ぶ特殊状態を決める 4 登録（この要素のコイン: エリカのクサイハナのミラクルかふん PMCG5-009#1・バタフリーのミラクルりんぷん neo2-009#0・ポリゴン2のデルタビーム neo3-051#0。ワザ全体のコイン: ひかるセレビィのミラクルリーフ neo4-013#1。ChosenStatus）のワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、ダメージを通常どおり与え、文面のコインを投げ（ミラクルリーフは相手についている「エネルギー」の個数ぶん。数えることは効果ではない。0 なら投げない）、選ぶ条件を満たしても、選ぶ前に受けるかを評価して特殊状態をひかりのはどうが防ぐ（選ぶ決定を出さず、仮の特殊状態を作らない。v0.218・v0.219 の voided_before_choice）。`ChosenStatus` に `light_pulse_effect_coin_path`（v0.232 の `_light_pulse_lock_coin_path`）を加え、`Coin.light_pulse_whole_coin_path` を相手のエネルギーの数で決める枚数とこのコインで決まる `ChosenStatus` に広げた。きぜつでコインを投げないこと、「うら」で選ばないこと、選ぶ側・選べる特殊状態、マヒの再付与の問いは変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 15 → 11（変わったのは 4 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。ダメージカウンター・ねころぶなどは HC3 のまま（[v0.235](light-pulse-chosen-status-coin-v0.235.md)）
- v0.236（2026-12-03。0.236.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、コインで相手にダメージカウンターをのせる 3 登録（ナツメのユンゲラーのライフダウン GD6-003#0・PMCG6-047#0（CountersToRemainingHp。この要素のコイン 1 枚。残りHPが 10 になるように）・セレビィのサイキックダメージ neo3-036#0（OpponentCountersByHeads。コイン 3 枚の「おもて」の数ぶん））のワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、文面のコインを投げ、「おもて」（サイキックダメージは 1 枚以上）でも、のせる前に受けるかを評価してダメージカウンターをひかりのはどうが防ぐ（ダメージカウンターをのせることはワザのダメージではなく「ダメージ以外の効果」。GR-2000-P320-COUNTER-MOVE。v0.224 のバリアーと同じ処理）。`CountersToRemainingHp` に `light_pulse_effect_coin_path`（v0.232 の `_light_pulse_lock_coin_path`）、`OpponentCountersByHeads` に `light_pulse_effect_coin_path`（新しい `_light_pulse_own_coin_path`。`_light_pulse_lock_coin_path` からこの要素のコインの確かめを除いた部分の切り出し。v0.224 のバリアーと同じ切り分け）を加えた。のせる数の計算と順、すでに残りHPが 10 ならコインを投げてのせないこと、きぜつの処理は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 11 → 8（変わったのは 3 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。ねころぶなどは HC3 のまま（[v0.236](light-pulse-counter-coin-v0.236.md)）
- v0.237（2026-12-03。0.237.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、ワザを使ったポケモン自身への処理もある 4 登録（カビゴンのねころぶ ES1-034#0・QSG-046#0（相手に 30 → ダメージを与えた後、自分をねむり → コインで相手をねむり）・サカキのニドリーナのどくばりタックル PMCG6-012#0（相手に 30 → 自分に 20 → コインでどく）・ひかるミュウのふしぎなほのお PRN-044#1（自分の炎エネルギーカード 1 枚をトラッシュ → 相手に 20 → コインでこんらんかねむり））のワザを使うとき、HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）で止めずに、相手へのダメージを与え、自分への処理は文面どおり・今までの順で行い、コインを 1 回投げ、相手への特殊状態をひかりのはどうが防ぐ。`Status.light_pulse_effect_coin_path` に、この要素より前の自分への処理を許す `_light_pulse_own_side_element` を加えた（v0.208・v0.209 のバリアーの条件を関数にした `_fixed_own_side_element` の自分へのダメージ・自分のエネルギーのトラッシュと、相手への通常のダメージを与えた後の自分の特殊状態。型そのものだけ）。ダメージを与えなかったねころぶの Z23、トラッシュできないときの失敗と複数あるときの選ぶ決定、きぜつの処理は変えない。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 8 → 4（変わったのは 4 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま。ツイスターなどは HC3 のまま（[v0.237](light-pulse-self-side-coin-v0.237.md)）
- v0.238（2026-12-04。0.238.0）: ひかりのはどう（やさしいカイリュー neo4-094。AttackEffectGuard）で守られた相手に、0.237.0 で HC3（UNRESOLVED_PREVENTED_EFFECT_COIN）のまま残った 4 登録（ピジョンのツイスター ES3-032#0（20 → 相手がきぜつしなければコイン → ついているカードを手札にもどす）・ナツメのゲンガーのやみのこえ PMCG6-054#1（40 → 相手がきぜつしなければコイン 2 枚 → 山札にもどす）・ネイティオのエナジーサイクル neo2-024#0（控えがいなければ失敗 → コイン → エネルギーカードを控えにつけ替える）・わるいドンファンのすくいなげ neo4-078#0（控えがいなければ失敗 → コイン → 手札にもどす・入れ替え））のワザを使うとき、止めずに、ダメージを与え、文面のコインを投げ、守られた相手の対戦ポケモンへの効果をひかりのはどうが防ぐ（はがすカード・つける控え・入れ替えるポケモンを選ぶ決定を出さない）。`ReturnAttachedCardsToHand.light_pulse_effect_coin_path`（v0.236 の `_light_pulse_own_coin_path`）と、`Coin.light_pulse_whole_coin_path` の移動の要素（`_light_pulse_whole_coin_move`。v0.216・v0.217 のバリアーの `_whole_coin_barrier_move` の条件を 5 つの型だけに使う）。v0.228 と同じプレイ用のエンジンの実装解釈（カード文面に基づく。当時の直接裁定は未確認）。ひかりのはどうの相手の 1,758 は HC3 4 → 0（変わったのは 4 登録だけ。どれも受理）、［バリアー］の相手の 1,758 は受理 1,606・HC3 0 のまま（[v0.238](light-pulse-last-hc3-v0.238.md)）
- v0.239（2026-12-04。0.239.0）: ゴース PMCG1-044 の［みちづれ］（持続する効果 DestinyBond）で双方がきぜつするとき、`flow._destiny_bond` の勝ち負けの確かめをプレイヤーごとの勝ちの条件（自分がサイドを取り終える・相手の場にポケモンがいなくなる。双方のきぜつ・カウントされないきぜつ・残りのサイドを反映）にし、片方だけが満たすなら HC2（UNRESOLVED_DESTINY_BOND_KNOCKOUT）で止めずに、双方にサイドが残る場合と同じきぜつの処理（同時のきぜつ。サイドの順番の決定 prize_first・サイド・勝ち負けの表）に送る（docs/destiny-bond-hc2-v0.238.md の読み S。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない。UQ-DESTINY-BOND-KO は未解決のまま）。双方が満たす場合（双方が最後のサイド・双方の場にポケモンがいない・片方はサイドでもう片方はベンチ）は HC2 のまま。発動の条件と有効な番、どちらも満たさない場合、destiny_bond_with_ko_prevention、ほかの反撃の効果は変えない。0.238.0 の監査の G118 対 E31 第3局の再対戦（vai-batch-db239-c1）は番 80 で座席 1 がサイドで勝った（[v0.239](destiny-bond-one-side-win-v0.239.md)）
- v0.240（2026-12-05。0.240.0）: こんらん状態のゴース PMCG1-044 の［みちづれ］（#1）を HC1（UNRESOLVED_DISCARD_ENERGY_TIMING）で止めずに、「超」エネルギーカードのトラッシュをこんらんのコイン（と p.309 の手順 4・ベイビィポケモンのルールのコイン）のあとのワザの効果にする。`DiscardEnergyThenSelfEffect` に `timing`（既定は `"unresolved"`）を加え、ゴースの［みちづれ］の登録だけを `timing="effect"`（既存の `TIMING_EFFECT` と `discard_energy` の決定）にした。「おもて」ならゴースのプレイヤーが「超」1 枚を選んで（1 枚でも決定）トラッシュし［みちづれ］がつく。「うら」ならトラッシュの決定はなく、自分への 20 できぜつすれば通常のきぜつの処理でついていたカードがすべてトラッシュに行く。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない（『オフィシャルブック2000』p.159 の kyuura の既存の転記を参照しただけで、画像は確かめていない。UQ-DISCARD-ENERGY-TIMING-CONFUSION は未解決のまま）。宣言の条件、こんらんでないときの処理、レインボーエネルギーの扱い、`when_lacking`、カードの文面、ほかの HC1 の登録 9 は変えない（こんらん状態でレインボーエネルギーで払う盤面は、HC1 ではなくこんらんなしと同じ UNRESOLVED_RAINBOW_ENERGY_TYPE で止まる）。0.239.0 の監査の C70 対 E31 第2局の再対戦（vai-batch-dbe240-c1）は番 38 の［みちづれ］が受理され、こんらんのコインは「うら」でゴースがきぜつ（4 枚がきぜつでトラッシュ）、番 87 に座席 0 が相手の山札切れで勝った（[v0.240](destiny-bond-confusion-effect-v0.240.md)）
- v0.241（2026-12-07。0.241.0）: マチスのマルマイン GD3-009 の［ショックボム］で、お互いの対戦ポケモンに与えるそれぞれ 20 ダメージに弱点・抵抗力を計算せず、Z9（UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE）で止めない。`CoinDamageBothActivesOnAttackDamage.ignores_weakness_resistance` を真にし、`kernel.power_damage_both_actives_on_tails` は効果が弱点・抵抗力を計算しないとき Z9 の比較をしない（カード ID の分岐なし）。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない（p.321 の弱点・抵抗力の計算はワザのダメージの計算の手順で、v0.10 の読取記録の p.138 の解説は［ショックボム］のダメージを特殊能力のダメージとしている。p.138 は弱点・抵抗力の扱いまでは書いておらず、当時の直接の裁定は確認していない）。元のワザのダメージ、発動の条件、コインの回数と順序、受ける対象、きぜつとサイド、C18（固定の 20 で双方がきぜつするときもコインの前に止める）、［わるいねぞう］・［ファイナルビーム］の Z9、カードデータは変えない。0.240.0 の監査の S87 対 W77 第3局の再対戦（vai-batch-sbf241-c1）は番 64 のヒトデマンの［たいあたり］が受理され、［ショックボム］は「うら」でヒトデマンとマルマインに 20 ずつ（ヒトデマンがきぜつ）、拒否 0 で番 87 に座席 0 が相手の山札切れで勝った（[v0.241](shock-blast-fixed-damage-v0.241.md)）
- v0.242（2026-12-07。0.242.0）: わるいギャラドス PMCG4-025 の［ファイナルビーム］・エレキッド neo1-044 の［わんぱくパンチ］・R団のカビゴン PMCG6-073 の［わるいねぞう］の特殊能力のダメージに弱点・抵抗力を計算せず、Z9（UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE）で止めない。`BeamOnKnockOut`・`CoinDamageOpponentActiveThenEndTurn` に `ignores_weakness_resistance`（真）を加えて比べを外し、`CounterattackDamageWhileAsleep` の値を真にした（カード ID の分岐なし。`kernel.power_damage_to_damage_source` の比べは残し、変異 S10 の証人は効果の型の値を偽にして確かめる）。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない（p.321 の弱点・抵抗力の計算はワザのダメージの計算の手順で、3 つとも特殊能力のダメージ。［わるいねぞう］は p.245 の解説が特殊能力によるダメージとしている。［ファイナルビーム］・［わんぱくパンチ］は印刷の文面だけで解説の記録はない。当時の直接の裁定は確認していない。play-policy-family-plan の PC-UNSTATED-WEAKNESS-RESISTANCE の推奨（案）「計算しない」の特殊能力のダメージの側）。［ファイナルビーム］の数え方（RB1・BZ2・CE1・CE2）・使う機会・コイン・C18・G40、［わんぱくパンチ］のコイン・番の終わり・1 回の制限・DB1・GN1・MT1・DF2、［わるいねぞう］のねむりの条件・C18、カードデータは変えない。［わんぱくパンチ］の相手のバトル場がうらのカードのときの Z9 は別の論点として残した。［わるいねぞう］は、ドーブル PRN-029 の「ペイント」の色マーカーで、今のカードでも計算するかで量が違う盤面がある。代表の構築盤面 16 件で、0.241.0 で Z9 だった 10 件のうち 8 件が進み、2 件は C18 で止まった。ほかの 6 件は 0.241.0 と一致した（[v0.242](power-damage-weakness-resistance-v0.242.md)）
- v0.243（2026-12-08。0.243.0）: ワザによるきぜつと、それがはたらかせた特殊能力のダメージによるきぜつ（C18。UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT）で、双方のきぜつとサイドを反映して勝ちの条件を満たすのが片方のプレイヤーだけなら、止めずに同じきぜつの処理で扱う（v0.239 の［みちづれ］と同じ読み S。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない）。勝ちの条件を `kernel.win_conditions` にまとめ、ワザのあとのきぜつの判定の枠の比べ（`check_simultaneous(one_side_win=True)`）・［ファイナルビーム］の使う答えの確かめ・［みちづれ］・比べる方法 legacy の確かめが使う（カード ID の分岐なし）。双方が満たす場合は C18、どちらも満たさない場合は今までどおり（［ファイナルビーム］は進み、枠の比べは C18）。同じきぜつの判定ではたらくほかの効果がある場合・決定の前の確かめ・はんげきのツメ・W24・S37・HC2・［わんぱくパンチ］のうらのカードの Z9 は変えない。代表の構築盤面 35 件で片方だけの 22 件が勝者まで進み、固定の自然な対戦の 3 局が C18 の拒否のあとで終局するように変わった（[v0.243](c18-one-side-win-v0.243.md)）
- v0.244（2026-12-08。0.244.0）: C18 で、2 匹のきぜつのあとどちらのプレイヤーも勝ちの条件を満たさない場合も、止めずに同じきぜつの処理で扱う（v0.243 の読み S。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない）。対象は［わるいねぞう］・［ショックボム］・カイリキーの「はんげき」の枠の比べ（`check_simultaneous(unless_both_win=True)`。止めるのは `kernel.win_conditions` を双方が満たすときと、ほかの効果の候補があるときだけ）と、比べる方法 legacy の確かめ（`v013_checks.counterattack_settled_unless_both_win`。すべての結果を試す）。番のプレイヤーがサイドを取る順番を選び、双方がサイドを取り、双方がバトル場に出して続ける（カード ID の分岐なし）。双方が満たす場合・ほかの効果がはたらく場合・答えていない選択がある段階（決定の前の確かめ）は C18。片方だけの場合・はんげきのツメ・W24・S37・HC2 は変えない。v0.13 の経路の参照データは変えず、違う 60 の呼び出しを `tests/fixtures/legacy_reference_rule_changed_calls_v0_244.json` に登録した。代表の構築盤面 20 件でどちらも満たさない 8 件が次の番まで進み、固定の自然な対戦の 14 局が C18 の拒否のかわりに続くように変わった（[v0.244](c18-no-win-v0.244.md)）
- v0.245（2026-12-08。0.245.0）: C18 と HC2（UNRESOLVED_DESTINY_BOND_KNOCKOUT）で、2 匹のきぜつのあと双方のプレイヤーが勝ちの条件を満たす場合も、止めずに同じきぜつの処理で扱う（v0.239〜v0.244 の読み S。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない）。番のプレイヤーがサイドを取る順番を選び、双方がサイドを取ったあとで既存の `judge.decide` で勝ち負けを決める（p.311 の表。条件の多い側の勝ち、同じ数ならサドン・デス）。C18 はワザのあとの判定（`check_simultaneous(after_attack=True)`）と［ファイナルビーム］の使う答えの確かめ（`knock_out_beam_problem`）をそろえ、HC2 は `flow._destiny_bond` の双方の勝ちの停止だけを外した（発動の条件・期間はそのまま。`destiny_bond_knockout` は投げられない）。比べる方法 legacy は `v013_checks.counterattack_settled`（すべての結果を試す。カード ID の分岐なし）。ほかの効果がはたらく場合・答えていない選択がある段階は C18、きぜつを防ぐ効果と重なる［みちづれ］は HC2、はんげきのツメ・W24・S37・先読みの上限と v0.13 の約束の実装は変えない。代表の構築盤面 34 件で双方が満たす 28 件（14 盤面 × サイドの順番 2 通り）がサドン・デスか条件の多い側の勝ちまで進み、固定の自然な対戦では v0.17b の 2 局が変わった。v0.13 の経路の参照データは変えず、違う呼び出しはなかった（[v0.245](both-win-v0.245.md)）
- v0.246（2026-12-09。0.246.0）: W24・S37（UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT。前の番のワザの効果で返すダメージの枠 `FrameKind.RETALIATION`: R団のファイヤーの［ほのおのかべ］・わるいカメールの［こうらがえし］・R団のエビワラーの［クロスカウンター］・ソーナンスのカウンター。同じ枠のリフレクトシールド・どくをだす）で、ワザによるきぜつと返すダメージによるきぜつを、ワザが解決し終え同じきぜつの判定でほかの効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・学習装置・［みちづれ］）の候補がなければ、止めずに同じきぜつの処理で扱う（C18 の v0.243〜v0.245 の読み S。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない。研究上の問い W24・S37 は決めていない）。番のプレイヤーがサイドを取る順番を選び、双方がサイドを取ったあとで `judge.decide` が勝ち負けを決める（どちらも勝たなければ双方がバトル場に出して続く・条件の多い側の勝ち・同じ数ならサドン・デス）。`kernel.check_simultaneous(after_attack=True)` が返す効果の枠でも止めず、比べる方法 legacy は `v013_checks.retaliation_settled` の盤面ですべての結果を試す。ほかの効果の候補がある場合・答えていない選択がある段階・v0.13 の約束の経路と先読みの上限のあとは W24・S37 で止める。ふしちょうはほかの効果に数えない。代表の構築盤面 33 件で変わった 28 件が 3 つの先読みの方法と候補 API で一致して進み、固定の自然な対戦 32 局（v0.13 21・v0.18c 7・v0.17b 4。5 局はサドン・デス）が変わり、v0.13 の経路の参照データは変えずに違う 120 の呼び出しと歩をそろえた 2 局を登録した。全体のテスト 416 モジュールが通った。 文書: [retaliation-both-ko-v0.246.md](retaliation-both-ko-v0.246.md)
- v0.247（2026-12-09。0.247.0）: C18・W24・S37（ワザによるきぜつと、そのワザがはたらかせたダメージによるきぜつ）で、同じきぜつの判定のほかの候補が学習装置 1 件だけなら止めず、既存の学習装置の決定（基本エネルギーカード 1 枚を移すか見送るか）のあと、2 匹のきぜつを同じきぜつの処理で扱う（学習装置はエネルギーを移すだけで、きぜつするポケモンと勝ちの条件を変えない。v0.243〜v0.246 の読み。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない。研究上の問い C18・W24・S37 は決めていない）。`kernel._other_ko_window_effects(single_exp_all=True)` が学習装置の候補 1 件を数えない。学習装置 2 件以上・こんじょう・［ファイナルビーム］・きあいのハチマキ・［みちづれ］・答えていない選択・v0.13 の約束の経路と先読みの上限のあとは止めるまま。学習装置の候補の条件と選択肢（レインボーエネルギーの RB3 など）も同じ。止める確かめのテストは学習装置 2 枚の盤面（`tests/helpers.py` の `with_two_exp_all`）に移した。代表の構築盤面 30 件で、移す・見送るの 24 件が 3 つの先読みの方法と候補 API で一致して進み、固定の自然な対戦は 0.246.0 と一致し、v0.13 の経路の参照データとの違いはない。全体のテスト 417 モジュールが通った。 文書: [exp-all-both-ko-v0.247.md](exp-all-both-ko-v0.247.md)
- v0.248（2026-12-09。0.248.0）: 同じ対戦ポケモンのきぜつに、同じ持ち主の学習装置だけが 2 つ以上候補になる場面を止めない。持ち主が次に処理する学習装置を選ぶ新しい決定 `exp_all_order` のあと、各学習装置で v0.247 と同じく基本エネルギーカード 1 枚を移すか見送る（`exp_all_energy`。まだ処理していない学習装置は続きの情報 `exp_all_remaining`）。同じ学習装置を二度処理せず、移したカードは次の選べるものに入らず、エネルギーカードがなくなれば残りの決定は出さない。すべて答えたあと、単独のきぜつと C18・W24・S37 の同時のきぜつで既存のきぜつの処理（サイド、`judge.decide` かバトル場に出す）に進む。学習装置を処理する順番を持ち主が選ぶのはプレイ用エンジンの実装解釈で、当時の公式の裁定ではない。`kernel._other_ko_window_effects(exp_all_group=True)` と `kernel.is_exp_all_group`。こんじょう・［ファイナルビーム］・きあいのハチマキ・［みちづれ］・答えていない選択・先読みの上限・v0.13 の約束の経路・RB3 は止めるまま。止める確かめのテストは学習装置ときあいのハチマキの盤面（`tests/helpers.py` の `with_exp_all_focus_band`）に移した。代表の構築盤面 86 件で、変わった 82 件が 3 つの先読みの方法・保存と復元・候補 API で一致して進み、固定の自然な対戦は 0.247.0 と一致し、v0.13 の経路の参照データとの違いはない。全体のテスト 418 モジュールが通った。 文書: [multi-exp-all-v0.248.md](multi-exp-all-v0.248.md)
- v0.249（2026-12-10。0.249.0）: 学習装置（neo4-109）で選べるものを基本エネルギーカードだけにする（`kernel.exp_all_options`）。場のレインボーエネルギーは、場で基本タイプのエネルギーを供給していてもカード分類は特殊エネルギーなので、文面の「基本エネルギーカード」に当たらないものとして入れない（v0.199 のエナジーコントロールと同じ読み。カード文面とカード分類に基づく実装解釈で、当時の直接の裁定は未確認）。`kernel.exp_all_unresolved` の学習装置だけの RB3 の判定を除いた。レインボーエネルギーだけなら、学習装置が 1 枚でも複数でも順番・つけ替えの決定を出さずにきぜつの処理に進み、基本エネルギーと混ざれば基本だけを示し、最後の基本を移した時点で残りの学習装置の決定を出さない。学習装置の LB1・CB1 の判定とほかのカードの RB3 は止めるまま（CB1 は不変条件を満たす盤面を作れないので盤面では確かめていない）。代表の構築盤面 42 件で、0.248.0 で止まった 33 件が直接のコマンド・3 つの先読みの方法・保存と復元・候補 API で一致して進み、関連のテスト 71 モジュール（1,899 件）・生成の確かめ 6 件が通った。 文書: [exp-all-basic-only-v0.249.md](exp-all-basic-only-v0.249.md)
- v0.250（2026-12-10。0.250.0）: 学習装置（neo4-109）で、きぜつする対戦ポケモンの［でんせつのからだ］（`effects.trainer_immunity`）がはたらいていれば、学習装置の候補にしない（`kernel.exp_all_offers`。学習装置はバトル場のポケモンからエネルギーカードを移す効果なので、「トレーナーカード」の効果を受けないポケモンからは移せないと読む。カード文面に基づく実装解釈で、当時の直接の裁定は未確認）。学習装置が何枚でも順番・つけ替えの決定を出さずにきぜつの処理に進み、学習装置はついたまま。0.249.0 までに作った状態の写し（pickle。前の版の写しを後の版で読む向きの互換）が待つこの決定・順番の決定は、その正規の形（選ぶと LB1 で止める印）なら読み込んで続けられる（見送るで進み、移すは状態・乱数・ログを変えずに LB1 で断る。`engine._exp_all_legend_body_problems`。止める印のない形は不変条件の問題）。状態スナップショット・再現用記録は版が違えば unsupported のまま。力がはたらいていなければ（ベトベトンの［かがくへんかガス］）今までどおり移すか見送るかを選べる。トレーナーの効果のほかの LB1・学習装置の CB1・ほかのカードの RB3 は止めるまま。ライコウの盤面 15 件とほかの LB1 の対照 2 件で、0.249.0 で LB1 で止まった 4 件が直接のコマンド・3 つの先読みの方法・保存と復元・候補 API で一致して進み、関連のテスト 72 モジュール（1,904 件）・生成の確かめ 6 件が通った。0.249.0 の写し 6 件（力がはたらく 4 件）が、0.249.0 で続けた結果と同じ状態・乱数・ログになり、写しの互換の修正のあと、変更にふれる 40 モジュール（1,270 件）が通った。 文書: [exp-all-legend-body-v0.250.md](exp-all-legend-body-v0.250.md)
- v0.251（2026-12-12。0.251.0）: わるいデンリュウ（neo4-046）の［かんでん］で、はたらきうる個体が 2 匹以上でも CV1（`UNRESOLVED_CONDUCTIVITY_MULTIPLE_SOURCES`）で止めず、1 匹分だけはたらいて 10 ダメージにする（`reactions.collect_attach`。説明の「ほかの…「かんでん」がはたらいているとき…はたらかない」を重ねてはたらくことを防ぐ読みとし、どの 1 匹かは説明が決めないので場の並び（バトル場、次にベンチの順）で最初のはたらきうる個体を発生源にする。`effects.CONDUCTIVITY_SOURCES_RULE`。プレイ用の実装解釈で、当時の直接の裁定は未確認。研究の問いは未解決のまま）。ねむり・マヒ・こんらん・力が消えている個体は数えない。つける操作の発動条件・特殊能力のダメージの処理・きぜつとサイドの順序は同じ。停止の方針の台帳で CV1 を投げない研究の停止コード（`historical`・`not_raised`）にし、規約の記録・診断のコード表・族ごとの設計案を作り直した（CV1 の場面を外しただけ）。0 匹・1 匹・2 匹以上・先頭だけはたらけない盤面と 10 ダメージのきぜつで直接のコマンドと候補 API が一致し、0.250.0 の監査で CV1 で止まった 2 局（F94 対 R86・G102 対 R86）を同じ条件で行い直すと、2 局とも最初の拒否の場面でつける操作が受理され、CV1 の拒否 0 で終局した。関連のテスト 22 モジュール（487 件）・生成の確かめ 7 件が通った。 文書: [conductivity-single-source-v0.251.md](conductivity-single-source-v0.251.md)
- v0.252（2026-12-12。0.252.0）: ナツメのバリヤード（PMCG6-046）の［てじな］で、手札をもどす答え（1 枚以上）を山札の中身によらずに受け付けて確定し、もどしたあとの山札の基本エネルギーカードを数える（`reaches`ではなく `ReturnHandThenRevealEnergy.resume`）。足りていれば今までどおり選び出し、1 枚以上あって足りないときだけ、選び出す前に FC1（`UNRESOLVED_STATED_CARDS_SHORT`）の途中停止（`interruption.check_quantity`。要素 `reveal_basic_energy_from_deck`。対戦の終端で、別の答えを試せる状態にもどさない。処理できる数は公開の記録に書かない `HIDDEN_COUNT_ELEMENTS`）。0 枚なら選び出す内容の対象がない（p.309）。もどす前の先読み・候補・check は山札の中身で変えない。v0.151〜v0.251 は持ち主の知識で足りないかもしれない答えを、実際の山札が足りていても拒否した。0 枚の答えの GS1・ほかのカードの FC1 は今までどおり。研究の問い（UQ-STATED-COUNT-SHORT）は未解決のまま。足りる・1 枚足りない・0 枚の盤面で直接のコマンドと候補 API・先読みの方式が一致し、もどす前の双子と途中停止のあとの公開の記録で山札の中身・枚数が見えないことを確かめた。0.250.0 の監査で FC1 で止まった 2 局（C72 対 W44・C95 対 W44）を同じ条件で行い直すと、2 局とも同じ決定に到達して答えが受理され、FC1 の拒否 0・途中停止なしで終局した。関連のテスト 21 モジュール（468 件）・生成の確かめ 6 件・配布の確かめが通った。 文書: [stated-cards-short-w44-v0.252.md](stated-cards-short-w44-v0.252.md)
- v0.253（2026-12-12。0.253.0）: ポケモンチェックの 1 の「指示されたこと」（悪エネルギー・くろこげマーカー・きのみ）がなく、2 の「どく」のダメージだけで両方のプレイヤーのポケモンが HP 以上になるとき、`UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT` で止めずに、実装解釈として両方にダメージを与えていっしょにきぜつの処理に送る（`procedures._pokemon_check_plan`・`resolution.flow._pokemon_check`）。サイドを先に取るプレイヤーは番を終えたプレイヤーが選び（既存の `prize_first`）、勝ち負けは既存の判定（同じ数ならサドン・デス）、続くなら次の番のプレイヤーからバトル場に出す。1 の「指示されたこと」がある盤面と、きぜつの処理の窓のふしちょうの問い（P19・P32。ダメージの前に確かめる）に当たる盤面は今までどおり止める。研究上の問いは未解決のまま。両方が交代して続く・片方の勝ち・同じ数の条件のサドン・デス・番を終えたのがプレイヤー 1 の盤面で、直接のコマンドと候補 API・先読みの方式が一致し、片方だけのきぜつ・1 の効果がある盤面・ふしちょうの盤面を対照にした。0.250.0 の監査でこの停止で止まった Z59 対 C116 の局を同じ条件で行い直すと、同じポケモンチェックに到達して両方がきぜつし、サイドのあと終局した。関連のテスト・代表的な固定の対戦・生成の確かめ 6 件・配布の確かめが通った。 文書: [pokemon-check-double-knockout-v0.253.md](pokemon-check-double-knockout-v0.253.md)
- v0.254（2026-12-12。0.254.0）: ポケモンチェックの 1 の「指示されたこと」で、悪エネルギーのダメージにより、きのみがはたらく条件を満たすかだけが変わるとき、`UNRESOLVED_POKEMON_CHECK_BERRY_ORDER`（BY1）で止めずに、プレイ用エンジンの実装解釈として、普段の処理と同じく悪エネルギーの効果を先に処理し、その時点の場できのみの条件を判断する（`procedures._step_one_stop`。カードの公式裁定ではない）。当てはめるのは、くろこげマーカーのダメージがなく、どの読み方も止まらず、悪エネルギーの効果（対象・量）がどの読み方でも同じで、悪エネルギーが先の読み方の結果が 1 つに決まり、途中で HP 以上になってからきのみで下がるポケモンがない場面だけ。それ以外の BY1（途中で HP 以上になる・きのみの回復が悪エネルギーの効果を変える・くろこげマーカー・きのみどうしの順番）は止めるまま。研究上の問いは未解決のまま。条件に届く 3 盤面・届かない 2 盤面・BY1 のままの対照 3 盤面を確かめ、0.250.0 の監査で BY1 で止まった W118 対 D81 の第 2 局を同じ条件で行い直すと、同じポケモンチェックに到達してきのみが使われ、BY1 の拒否 0・途中停止なしで終局した。関連のテスト・代表的な固定の対戦・生成の確かめ 6 件・配布の確かめが通った。 文書: [pokemon-check-berry-order-v0.254.md](pokemon-check-berry-order-v0.254.md)
- v0.255（2026-12-16。0.255.0）: 場の外（手札・山札・トラッシュ）のレインボーエネルギー（PMCG4-065）を、説明の「「X」エネルギーカード」に当たらない色のない特殊エネルギーカードとして扱い、RB2（`UNRESOLVED_RAINBOW_ATTACH_AS_TYPE`）・FV1（`UNRESOLVED_FERVOR_RAINBOW_ENERGY`）で止めない（`effects.OFF_FIELD_RAINBOW_RULE`。プレイ用エンジンの実装解釈で、カードの公式裁定ではない。2026-12-16 に利用者が決めた。既定の動作なので厳密な規約の集合でも同じ）。「「X」エネルギーカード」を手札・山札・トラッシュから選ぶ効果で選べるものに入れず、山札の上からトラッシュしたカードの中の「「X」エネルギーカード」に数えず、手札に加えない。山札・サイドにレインボーエネルギーがあるかもしれないことで使う前に止めることはなくなった。場のレインボーエネルギー（RB1・RB3・RB4）、トラッシュから手札に加える効果の RB5、枚数が足りないかもしれないときの FC1、選べるカードを確かめられないときの PW3 は今までどおり。研究の問い（RB2・FV1）は未解決のままで、停止の方針の台帳では投げない研究の停止コード（`historical`・`not_raised`）にした。0.254.0 の全デッキの監査での拒否は FV1 49 回・RB2 38 回（この版では監査の対局を行い直していない）。 文書: [off-field-rainbow-v0.255.md](off-field-rainbow-v0.255.md)
- v0.256（2026-12-16。0.256.0）: 山札の上から決まった枚数をトラッシュする効果で山札が足りないとき（HC6。`UNRESOLVED_DISCARD_DECK_SHORT`）、山札にあるだけ（0 枚をふくむ）をトラッシュして、そのあとの処理を行うプレイ用の続行規約 `PC-DISCARD-DECK-SHORT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR9@1`（TR8@1 の 27 規約 + 1）に入れた（2026-12-16 の利用者の決定。決定用の一覧の G2 のうち D11。公式の裁定・kyuura の研究上の解決ではない）。対象は HC6 を投げる 7 か所（熱血!・［あばれんぼう］・［おたけび］・要素 `MillOwnDeck`・`MillOpponentDeck`・`DiscardOwnEnergy` の deck_limit）。足りなかったときだけ、トラッシュのすぐ前に規約を当てた記録を書く（公開の数だけ）。トラッシュしたカードを読む処理は、実際にトラッシュしたカードだけで行う。既定の集合・既存の集合の動作と照合値は変えていない（厳密側は今までどおり HC6 で止まる）。やまやきの 0 枚（HC5）・［おたけび］のほかの問いは今までどおり。同じ決定の FC1（D9）は次の版。監査の対局は行っていない。 文書: [play-convention-tr9-v0.256.md](play-convention-tr9-v0.256.md)
- v0.257（2026-12-16。0.257.0）: 説明が決まった数のカード・ポケモンを選ばせるとき、選べるものがその数より少ない場面（FC1。`UNRESOLVED_STATED_CARDS_SHORT` の事例 #public-counts・#deck-contents）で、あるだけを選んで、そのあとの処理を行うプレイ用の続行規約 `PC-STATED-CARDS-SHORT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR10@1`（TR9@1 の 28 規約 + 1）に入れた（2026-12-16 の利用者の決定。決定用の一覧の G2 のうち D9。公式の裁定・kyuura の研究上の解決ではない）。対象はトレーナー 8 枚（メンテナンス・超エネルギーリムーブ・エネルギーアーク・エネルギー増幅装置・クルミ・カツラのクイズ その2・カードめくりゲーム・ロケット団の暗躍）と、ワザの要素 9 つ（たつまき・かくさんソーラービーム・おにびあつめ・ラッキーたまご・てじな・おどろかす・バブルジャンプ・ゆうでん・はらだいこ）。選べるものが 0 で、使う前に公開の情報で分かるトレーナーは使えない（規約による不正な操作 `NO_CARDS_FOR_STATED_COUNT`。4 枚は利用者の決定、メンテナンス・クルミ・超エネルギーリムーブは同じ形を当てた実装の読み方）。ワザの効果で 0 ならその内容を処理せず、エネルギーアークで 0 なら選ばずに山札を切る。山札の中身で決まる場面は、使う前・宣言の前に断らない。てじなは途中停止にせず、あるだけ選び出す。足りなかったときだけ、処理の前に規約を当てた記録を書く（公開の数だけ）。既定の集合・既存の集合の動作と照合値は変えていない（厳密側は今までどおり FC1 で止まる）。「最大 N」の 0 の答え（GS1・UPZ1）・［KEEP］などの別の問いは今までどおり。停止の方針の台帳の FC1 の事例の箇所を、今のコードから求める形にした。監査の対局は行っていない。 文書: [play-convention-tr10-v0.257.md](play-convention-tr10-v0.257.md)
- v0.258（2026-12-16。0.258.0）: 説明の「最大 N」「好きなだけ」（「のぞむなら」「てよい」がない）の決定に 0 を答えた場面で、0 を受け付けて、そのあとの処理（山札を切る・コイン・次のプレイヤーの決定・ワザのほかの内容）に進むプレイ用の続行規約 `PC-UP-TO-ZERO-CHOICE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR11@1`（TR10@1 の 29 規約 + 1）に入れた（2026-12-16 の利用者の決定。決定用の一覧の G1。範囲は族 PF-UP-TO-ZERO の全部。公式の裁定・kyuura の研究上の解決ではない）。この版の対象は 10 の停止コード（GS1・HC5・HC7・RKB1・HZ1・NG1・PD2・RT1・SR2・UPZ1）で、トレーナー 9 つの型（夜の廃品回収・カツラのギャンブル・ポケモン図鑑HANDY505 の再録の版・ロケット団のワナ・たたきつけろ!挑戦状・超エネルギー回収・エネルギーチャージ・エネルギー増幅装置・ポケモン育て屋夫婦）と、ワザの要素 14 個（やまやき・エネルギーきゅうしゅう・しおまねき・せいちょう・ひざしをかえす・しんかのほうし・ようせいのきせき・よいおこない・ファイヤーラッシュ・ロックブラスト・ギガスパーク・てじな・みらいよち・ふしぎなかおりなど）。選べるものが公開の情報で 0 のトレーナー 3 枚（夜の廃品回収・カツラのギャンブル・ロケット団のワナ）は使えない（規約による不正な操作 `NO_CARDS_FOR_UP_TO_CHOICE`。D6 の決定と同じ形を当てた実装の読み方）。0 を受け付けたときだけ、規約を当てた記録を書く（決めたプレイヤーと、選べたものの数）。特殊能力の 0 枚（PW3。D6）は決定済みで、実装は次の版。採用済みの ER9・H4 の規約と経路、既定の集合・既存の集合の動作と照合値は変えていない（厳密側は今までどおり止まる）。監査の対局は行っていない。 文書: [play-convention-tr11-v0.258.md](play-convention-tr11-v0.258.md)
- v0.259（2026-12-16。0.259.0）: 特殊能力で選ぶカードが 0 枚になる場面（`UNRESOLVED_POWER_ZERO_CARDS`。PW3。決定用の一覧の D6）のプレイ用の続行規約 `PC-POWER-ZERO-CARDS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR12@1`（TR11@1 の 30 規約 + 1）に入れた（2026-12-16 の利用者の決定: 場所で分ける。公式の裁定・kyuura の研究上の解決ではない）。選べるものがあるのに 0 枚を選ぶなら受け付ける（ようぶんきゅうしゅう・ファイヤーレイズ・てしたをよぶ・ファイヤーブースト。山札を見たなら切る）。自分の山札から選び出す特殊能力（しんかのひかり・FIND・JOIN・YIELD・GIVE・ボスをよぶ・INCREASE・てしたをよぶ）は、山札が 1 枚以上なら使えて、選べるカードがなければ選ばずに山札を切って終える。選ぶもの・見るものがないことが公開の情報で分かるとき（場・トラッシュ・山札やサイドの枚数・ベンチの空き）は使えない（宣言して使う特殊能力は規約による不正な操作 `NO_CARDS_FOR_POWER`、場に出たときの特殊能力は機会を出さない）。対象は PW3 を投げる特殊能力の 16 の型。山札 0 枚・「ばける」の手札・機会を出さない形は、決定を当てた実装の読み方。0.258.0 の `PC-UP-TO-ZERO-CHOICE@1` の記録は、相手に見せない決定（山札・手札から選ぶ）の選べる数を書かないように直した（不具合の修正。規約の内容・照合値は同じ）。既定の集合・既存の集合の動作と照合値は変えていない（厳密側は今までどおり止まる）。監査の対局は行っていない。 文書: [play-convention-tr12-v0.259.md](play-convention-tr12-v0.259.md)
- v0.260（2026-12-16。0.260.0）: バトル場のポケモンが［でんせつのからだ］で「トレーナーカード」の効果を受けないとき、そのポケモンを対象にするトレーナーの場面（`UNRESOLVED_LEGEND_BODY_TRAINER_TARGET`。LB1。決定用の一覧の D1）のプレイ用の続行規約 `PC-LEGEND-BODY-TRAINER-TARGET@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR13@1`（TR12@1 の 31 規約 + 1）に入れた（2026-12-16 の利用者の決定: 選べて使える。そのポケモンへの効果だけが起こらない。公式の裁定・kyuura の研究上の解決ではない）。規約がはたらくのは、効果の登録の型に印（`legend_body_no_effect`）のある 7 つの型（ポケモンいれかえ・突風・プラスパワー・なんでもなおし・きずぐすり・ディフェンダー・エネルギー・リムーブと超エネルギーリムーブ。場のポケモンにふれる処理の段が、対象 1 匹への 1 つの効果だけの型）。処理の段が効果を受けないポケモンを変えるなら、その段を行わずに使い終える（入れ替えは控えの側も動かない。つけて使うトレーナーはつけずにトラッシュする）。決定では、効果を受けないポケモン・そのカードを選べて、選んだら効果を与えずに使い終える（超エネルギーリムーブの自分のエネルギーカードは払ったまま）。規約を当てた記録（使ったプレイヤー・ポケモンの番号・カード）と `trainer_effect_blocked` を書く。印のないトレーナー（同じ段に条件の支払い・コインがある型）は、この集合でも LB1 で止まる。既定の集合・既存の集合の動作と照合値は変えていない。D2（RD9）・D4（HC4）は同じ日に利用者が決めた（実装は次の版から）。あわせて、0.254.0 の監査で止まった 297 局を 0.259.0・TR12 でやり直した記録を足した（拒否 1,412 件 → 1,215 件。簡易の実行）。この版の監査の対局は行っていない。 文書: [play-convention-tr13-v0.260.md](play-convention-tr13-v0.260.md)・[play-stop-rerun-v0.259.md](play-stop-rerun-v0.259.md)
- v0.261（2026-12-17。0.261.0）: ワザの効果でバトル場のポケモンが山札・手札にもどり、同じワザで HP 以上になったポケモンがいる場面（`UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT`。RD9。決定用の一覧の D2）のプレイ用の続行規約 `PC-LEAVE-KNOCKOUT-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR14@1`（TR13@1 の 32 規約 + 1）に入れた（2026-12-16 の利用者の決定: きぜつの処理（サイド・勝ち負け）を先に行い、対戦が続くなら次の番のプレイヤーから空いたバトル場に出す。公式の裁定・kyuura の研究上の解決ではない）。規約がはたらくのは、バトル場のポケモンをもどすワザの要素の 6 つの型（自分を山札にもどす・自分を手札にもどす・バブルジャンプ・相手を手札にもどす・相手を山札にもどす・お互いを山札にもどす）。もどす直前に規約を当てた記録（ワザを使ったプレイヤー・ワザ・もどすポケモンの持ち主と番号・HP 以上のポケモンの番号）を書き、そのあとはワザのあとの既存の処理（きぜつの判定 → きぜつの処理 → サイド → 勝ち負け → バトル場に出す）を使う。相手の対戦ポケモンをもどすワザ・行き先が手札のワザにも同じ順番を当てたのは、決定を当てた実装の読み方。ワザの途中でかわりの対戦ポケモンを出すワザと、控えポケモンを山札にもどすワザは、この集合でも RD9 で止まる（今の対応カードでは起こらない）。既定の集合・既存の集合の動作と照合値は変えていない。D4（HC4）の実装は次の版。 文書: [play-convention-tr14-v0.261.md](play-convention-tr14-v0.261.md)
- v0.262（2026-12-17。0.262.0）: 必要なエネルギーに無色がまざるワザの「ワザに必要なエネルギーよりも多く「水」エネルギーがついている時」の多いエネルギーの数（`UNRESOLVED_EXTRA_ENERGY_COLORLESS`。HC4。決定用の一覧の D4）のプレイ用の続行規約 `PC-EXTRA-ENERGY-COLORLESS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR15@1`（TR14@1 の 33 規約 + 1）に入れた（2026-12-16 の利用者の決定: 無色のぶんを「水」以外のエネルギーから先に払ったものとして、残った「水」エネルギーを数える。公式の裁定・kyuura の研究上の解決ではない）。規約がはたらくのは、効果の登録の型 `ExtraEnergyDamageMixed` のワザ 7 つ（ニョロボン・シャワーズ・シードラ・オムスター・コダック・シェルダー・ニョロゾ）。読み方で数が変わるときだけ、数えた数を規約を当てた記録（ワザを使ったプレイヤー・ワザ・ポケモンの番号・数）に書く。「水」エネルギーだけがついているときは、無色のぶんも「水」で払った数にする（決定を当てた実装の読み方）。読み方で数が変わらない盤面、既定の集合・既存の集合の動作と照合値は変えていない。2026-12-16 に決まった D1・D2・D4 は、この版まででそろった。 文書: [play-convention-tr15-v0.262.md](play-convention-tr15-v0.262.md)
- v0.263（2026-12-17。0.263.0）: こんらんしたワザで自分が受ける 20 ダメージが「ワザによるダメージ」か（`UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS`。A11。決定用の一覧の D3）のプレイ用の続行規約 `PC-CONFUSION-DAMAGE-AS-ATTACK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR16@1`（TR15@1 の 34 規約 + 1）に入れた（2026-12-17 の利用者の決定: プラスパワー・ディフェンダーを当てはめる。同じ問いで止めていたほかの効果にも広げる。公式の裁定・kyuura の研究上の解決ではない）。基本の 20 から、ワザのダメージの計算の順番で、ついているトレーナー・特殊エネルギー、「マイナスイオン」「あまえる」「いやなおと」、常にはたらく特殊能力（きょうぼう・くつろぐかおり）、スタジアム（マダツボミのとう）、のろいマーカーの「×4」を当てはめる。「こうてつか」を持つポケモンは、このダメージでも「きぜつ」しない。こんらんのダメージの記録に規約で計算した印（`as_attack_damage`）を書き、規約を当てた記録（ワザを使ったプレイヤー・ワザ・ポケモンの番号・ダメージ）を書く。計算の順番の決定が要る場面は今までどおり止める（決定を当てた実装の読み方）。A11 で止めていなかった場面、既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr16-v0.263.md](play-convention-tr16-v0.263.md)
- v0.264（2026-12-17。0.264.0）: ポリゴンの「ハイパーテクスチャー」で色マーカーののっていないポケモンを選んだとき（`UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET`。HX1。決定用の一覧の D7）のプレイ用の続行規約 `PC-HYPER-TEXTURE-UNMARKED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR17@1`（TR16@1 の 35 規約 + 1）に入れた（2026-12-17 の利用者の決定: 色マーカーがのっていなければ何もしない。公式の裁定・kyuura の研究上の解決ではない）。のっていないポケモンも止めずに選べ、選ぶと、取りのぞかず、色を選ぶ決定を出さず、色マーカーをのせない。規約を当てた記録（ワザを使ったプレイヤー・ワザ・選んだポケモンの持ち主と場の番号）を書く。どのポケモンにものっていなくてもワザを宣言できること・のっていないポケモンの「ワザをうけない」状態・「とうめい」を評価しないこと・相手のワザとして使うときも同じにすることは、決定を当てた実装の読み方。色マーカーののっているポケモンを選ぶ処理、既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr17-v0.264.md](play-convention-tr17-v0.264.md)
- v0.265（2026-12-17。0.265.0）: ルージュラの「ヨガのポーズ」の「相手のポケモンにのっているダメージカウンター」（`UNRESOLVED_OPPONENT_POKEMON_COUNTERS`。CD4。決定用の一覧の D10）のプレイ用の続行規約 `PC-OPPONENT-POKEMON-COUNTERS-ACTIVE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR18@1`（TR17@1 の 36 規約 + 1）に入れた（2026-12-17 の利用者の決定: 相手の対戦ポケモンのダメージカウンターだけを数える。公式の裁定・kyuura の研究上の解決ではない）。相手の控えポケモンにダメージカウンターがのっていても止めず、のっていないときと同じ式（ダメージの目安の数字 + 相手の対戦ポケモンのダメージカウンターの数 × 10）で計算する。規約を当てた記録（ワザを使ったプレイヤー・ワザ・相手の対戦ポケモンの場の番号・数えた数）を書く。こんらんのコインの前に止めないこと・相手のワザとして使うときも同じ式にすること・ダメージを受けない相手でも数えるところまでは同じにすることは、決定を当てた実装の読み方。控えにのっていないときの計算、「相手にのっている」と書くワザ、既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr18-v0.265.md](play-convention-tr18-v0.265.md)
- v0.266（2026-12-17。0.266.0）: ピジョンの「オウムがえし」で出すワザに必要なエネルギー（`UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS`。MM2。決定用の一覧の D13）のプレイ用の続行規約 `PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR19@1`（TR18@1 の 37 規約 + 1）に入れた（2026-12-17 の利用者の決定: 写すワザのエネルギー・条件は求めない。公式の裁定・kyuura の研究上の解決ではない）。入れたのはエネルギーの部分だけで、出すワザに必要なエネルギーをこのカードのエネルギーで払えなくても、止めずに受けたワザの処理に切りかえる。規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ・ワザを使ったポケモンの場の番号）を書く。出すワザの説明が書く条件をみたさないときは、みたさない条件のあとの処理が決まっていないので、この集合でも MM2 で止める。条件を先に確かめる順番・ついているエネルギーで決まる処理をこのカードのエネルギーで計算することは、決定を当てた実装の読み方。払えるときの処理、MM1・未対応の停止、既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr19-v0.266.md](play-convention-tr19-v0.266.md)
- v0.267（2026-12-18。0.267.0）: 説明が弱点・抵抗力について書いていない控えへのダメージ（`UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE`。JS1。決定用の一覧 play-stop-decision-sheet-v0.266.md の E1）のプレイ用の続行規約 `PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR20@1`（TR19@1 の 38 規約 + 1）に入れた（2026-12-18 の利用者の決定: 弱点・抵抗力を計算しない。公式の裁定・kyuura の研究上の解決ではない）。計算するかどうかで受けるダメージが変わる控えのポケモンがいても、止めずに、弱点・抵抗力を計算しないでダメージを与える。控えを選ぶワザでは、選ぶと止めていた控えも選べる。規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・控えのポケモンの場の番号）を書く。JS1 で止めていたすべての箇所（控えの全員が受ける要素・選んだ控えが受ける要素・相手が選ぶ要素）に当てることは、決定を当てた実装の読み方。計算するかどうかで変わらないときの処理、ダメージのほかの読み方の停止、既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr20-v0.267.md](play-convention-tr20-v0.267.md)
- v0.268（2026-12-18。0.268.0）: ワザの効果を受けない相手の対戦ポケモンへの効果だけを決めるコイン（`UNRESOLVED_PREVENTED_EFFECT_COIN`。HC3。決定用の一覧 play-stop-decision-sheet-v0.266.md の E2）のプレイ用の続行規約 `PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR21@1`（TR20@1 の 39 規約 + 1）に入れた（2026-12-18 の利用者の決定: コインは説明どおり投げ、結果は使わない。公式の裁定・kyuura の研究上の解決ではない）。その要素のコイン 1 枚が相手の対戦ポケモンへの効果だけを決める箇所で、止めずにコインを 1 回投げ、「おもて」でも効果を無効にする状態が効果を無効にする。規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・受ける側のプレイヤー・ポケモンの場の番号）を書く。この版で当てるのは HC3 のこの箇所だけで、HC3 のほかの箇所（ワザ全体のコインなど）と、E2 の残りの停止コード（`UNRESOLVED_PREVENTED_COIN_DAMAGE`・`UNRESOLVED_EVADED_EFFECT_COIN` の残り）は今までどおり止まる（決定を当てた実装の読み方）。既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr21-v0.268.md](play-convention-tr21-v0.268.md)
- v0.269（2026-12-18。0.269.0）: ダメージを受けないポケモンへのダメージの量だけを決めるコイン（`UNRESOLVED_PREVENTED_COIN_DAMAGE`。v0.4b。決定用の一覧 play-stop-decision-sheet-v0.266.md の E2）のプレイ用の続行規約 `PC-PREVENTED-COIN-DAMAGE-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR22@1`（TR21@1 の 40 規約 + 1）に入れた（2026-12-18 の利用者の決定: コインは説明どおり投げ、結果は使わない。公式の裁定・kyuura の研究上の解決ではない）。ワザ全体のコイン・ワザの失敗のコイン・選ぶ個体へのダメージのコインの前の確かめ（相手の対戦ポケモンへのダメージ・控えへのダメージ）と、ダメージの要素のコインの前の確かめで、止めずに説明どおりコインを投げ、ダメージを無効にする状態がダメージを無効にする。規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・ポケモンの場の番号）を書く。この版で当てるのはこの 3 か所だけで、v0.4b のほかの箇所（控えポケモンを選ぶダメージ・配るダメージなど）と、`UNRESOLVED_EVADED_EFFECT_COIN` の残りは今までどおり止まる（決定を当てた実装の読み方）。既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr22-v0.269.md](play-convention-tr22-v0.269.md)
- v0.270（2026-12-18。0.270.0）: 「とうめい」で受けないと決まったあとの、効果を決めるコイン（`UNRESOLVED_EVADED_EFFECT_COIN`。T19b。決定用の一覧 play-stop-decision-sheet-v0.266.md の E2）のプレイ用の続行規約 `PC-EVADED-EFFECT-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR23@1` に入れた（2026-12-18 の利用者の決定: コインは説明どおり投げ、結果は使わない。公式の裁定・kyuura の研究上の解決ではない）。新しい経路は、「にげる」の禁止だけを決めるその要素のコインと、特殊状態の要素 1 つだけを決めるワザ全体のコインの 2 つ。1 つの場面に 2 つの規約を置けないので、TR23 は TR22@1 の 41 規約のうち、v0.197 の規約 `PC-T19B-NULLIFIED-STATUS-COIN@1` を、その経路と新しい経路を持つ新しい規約に入れかえた 41 規約（v0.197 の経路の処理と記録の項目は同じ）。新しい経路は規約の内容の paths で照会する（`continuation_for_path`）。T19b のほかの箇所は今までどおり止まる（決定を当てた実装の読み方）。既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr23-v0.270.md](play-convention-tr23-v0.270.md)
- v0.271（2026-12-18。0.271.0）: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザ（`UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE`。PG1。決定用の一覧 play-stop-decision-sheet-v0.266.md の E9）のプレイ用の続行規約 `PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR24@1`（TR23@1 の 41 規約 + 1）に入れた（2026-12-18 の利用者の決定: 弱点・抵抗力がなければ何もしない。公式の裁定・kyuura の研究上の解決ではない）。色を選ぶ決定を出さず、弱点・抵抗力の色をかえる効果を与えない。「変えてよい」ワザでも決定を出さないこと・相手の対戦ポケモンの弱点では今までの停止と同じ位置（受けるかの評価のあと）で当てることは、決定を当てた実装の読み方。既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr24-v0.271.md](play-convention-tr24-v0.271.md)
- v0.272（2026-12-19。0.272.0）: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く同じ力が 2 匹以上ではたらきうるとき（`UNRESOLVED_SELF_EXCLUDING_POWER_COPIES`。DF1。決定用の一覧 play-stop-decision-sheet-v0.266.md の E6）のプレイ用の続行規約 `PC-SELF-EXCLUDING-POWER-ONE-WORKS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR25@1`（TR24@1 の 42 規約 + 1）に入れた（2026-12-18 の利用者の決定: 1 つだけはたらく。公式の裁定・kyuura の研究上の解決ではない）。当てるのは［わるいはどう］の箇所だけ（コインと追加は 1 匹ぶん）。どれがはたらくかを決めないこと（結果は変わらない。コインの記録に書く持ち主は候補の最初）・候補の追加の量が同じときだけ続けることは、決定を当てた実装の読み方。［DARK df］・［NORMAL df］ のダメージの計算の 3 か所と、［わるいはどう］のほかの停止（DP1）は止まるまま。既定の集合・既存の集合の動作と照合値は変えていない。 文書: [play-convention-tr25-v0.272.md](play-convention-tr25-v0.272.md)
- v0.273（2026-12-19。0.273.0）: ワザの処理が終わって変身の状態が変わり、HP がのっているダメージ以下になったポケモンのきぜつの時点（`UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`。TK1。決定用の一覧 play-stop-decision-sheet-v0.266.md の E4）のプレイ用の続行規約 `PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR26@1`（TR25@1 の 43 規約 + 1）に入れた（2026-12-19 の利用者の決定: その処理のきぜつといっしょに判定する。公式の裁定・kyuura の研究上の解決ではない）。当てるのは、ワザの要素のあと・きぜつの判定の前の解除の箇所で、HP がダメージ以下になる向きだけ（止めずに進み、そのワザのきぜつの判定で判定する）。当てる箇所と向きを限ることは実装の読み方。以下でなくなる向き・特殊能力やトレーナーの処理の終わりの解除・きぜつの処理のあとの最大HPの確かめ・ポケモンチェックの中の TK1 は止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr26-v0.273.md](play-convention-tr26-v0.273.md)
- v0.274（2026-12-19。0.274.0）: 説明が「ダメージを与えた後、…」の効果で、そのダメージの要素がダメージを与えなかったとき（`UNRESOLVED_EFFECT_AFTER_NO_DAMAGE`。Z23。決定用の一覧 play-stop-decision-sheet-v0.266.md の E3）のプレイ用の続行規約 `PC-EFFECT-AFTER-NO-DAMAGE-APPLIES@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR27@1`（TR26@1 の 44 規約 + 1）に入れた（2026-12-19 の利用者の決定: ダメージを与えなくても、あとの効果は与える。公式の裁定・kyuura の研究上の解決ではない）。当てるのは Z23 で止める 4 つの要素（特殊状態・相手の入れ替え・自分の入れ替え・自分を山札にもどす）で、止めずにあとの効果の要素を今までどおり続ける（その要素のほかの確かめは変えない）。受けるポケモンがうらのカードで、おもてにしてトラッシュした場面（Z23-d）を入れないことは実装の読み方で、止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr27-v0.274.md](play-convention-tr27-v0.274.md)
- v0.275（2026-12-19。0.275.0）: ［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき（`UNRESOLVED_TRANSFORM_ENERGY_COUNT`。TE1。決定用の一覧 play-stop-decision-sheet-v0.272.md の E5）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR28@1`（TR27@1 の 45 規約 + 1）に入れた（2026-12-19 の利用者の決定: 数える・トラッシュするときも、どの色としても扱う。範囲は監査の対局で止まった箇所だけ。公式の裁定・kyuura の研究上の解決ではない）。当てるのは 2 つの要素（多いエネルギーの追加のダメージ `ExtraEnergy`・自分のエネルギーカードのトラッシュ `DiscardOwnEnergy`）。ついているカードがすべて基本エネルギーカードのときだけ当てること（特殊エネルギーは TE2）・色の範囲のどの読み方にも入っている色だけに当てること・［すごいへんしん］を入れないことは実装の読み方で、止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr28-v0.275.md](play-convention-tr28-v0.275.md)
- v0.276（2026-12-19。0.276.0）: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき（`UNRESOLVED_ENERGY_DRAIN_NO_ENERGY`。DR13。決定用の一覧 play-stop-decision-sheet-v0.272.md の E7）のプレイ用の続行規約 `PC-ENERGY-DRAIN-NO-ENERGY-COIN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR29@1`（TR28@1 の 46 規約 + 1）に入れた（2026-12-19 の利用者の決定: コインは投げ、結果は使わない。公式の裁定・kyuura の研究上の解決ではない）。止めずに、持ち主がコインを 1 回投げ、今までと同じ判定の記録を書き、「おもて」でも決定を出さず何もトラッシュしない。DR8 の確かめを先にすること・ダメージを与えたポケモンに［KEEP］もはたらく場面を入れないことは実装の読み方で、止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr29-v0.276.md](play-convention-tr29-v0.276.md)
- v0.277（2026-12-19。0.277.0）: 「じごくのほのお」でトラッシュする悪エネルギーの「+10」（`UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS`。DK1。決定用の一覧 play-stop-decision-sheet-v0.272.md の E8）のプレイ用の続行規約 `PC-DISCARDED-ENERGY-BONUS-APPLIES@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR30@1`（TR29@1 の 47 規約 + 1）に入れた（2026-12-19 の利用者の決定: トラッシュする悪エネルギーの「+10」も、このワザのダメージに当てはめる。公式の裁定・kyuura の研究上の解決ではない）。止めずに、説明どおりトラッシュし、トラッシュする前に計算した値を同じ段階（5 段階）で、そのワザの相手の対戦ポケモンへのダメージに加える。決定をまたいでも同じ値を使うこと・［くつろぐかおり］がバトル場ではたらく場面を入れないことは実装の読み方で、その場面は止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr30-v0.277.md](play-convention-tr30-v0.277.md)
- v0.278（2026-12-19。0.278.0）: オニスズメの「オウムがえし」（受けたダメージと効果を与えるワザ）の 2 つの問い（`UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`。OM1。決定用の一覧 play-stop-decision-sheet-v0.272.md の E10・`UNRESOLVED_MIRROR_MOVE_NON_ATTACK`。OM2。同じ一覧の F6）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE@1`・`PC-MIRROR-MOVE-ATTACK-ONLY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR31@1`（TR30@1 の 48 規約 + 2）に入れた（2026-12-19 の利用者の決定: 受けたものを 1 度だけ与え、与えた効果はふつうに続く。相手のワザで受けたダメージ・効果だけを与える。公式の裁定・kyuura の研究上の解決ではない）。OM1 の規約は、受けた続く効果がねむり・こんらんのどちらか 1 つだけのときに当て、受けたダメージのあとにその特殊状態を与える（要素 `programs.ReflectedLasting`）。どく・持続する効果・2 つ以上の特殊状態を受けていた場面を入れないことは実装の読み方で、その場面は止まるまま。OM2 の規約は、相手のワザで受けた記録だけを読む。既定の集合・既存の集合は変えていない。文書: [play-convention-tr31-v0.278.md](play-convention-tr31-v0.278.md)
- v0.279（2026-12-19。0.279.0）: 番をまたぐ効果を与えるワザを、相手のワザとして使えるようにした（要素 `programs.SelfRetaliation`・`SelfSecretePoison`・`OpponentAttackLock`・`OpponentPursuitOnRetreat` の `copy_problem` をなくした。v0.278 までは、エンジンの未対応 `UNSUPPORTED_COPIED_ATTACK`・ピジョンの「オウムがえし」では `UNSUPPORTED_MIRROR_MOVE_ATTACK`）。効果を与えたワザを印刷したカードは v0.49 の `attack_card` で記録し、書き出しの形は変えていない。ルールの読み方・続行規約・規約の集合は変えていない（どの集合でも同じ動作）。写したポケモンのカードにないワザを指す効果（`SelfAttackLock`・`SelfNextTurnAttackDamage`・`SelfFailureWaiver`）と、場に出てから 1 回しか使えないワザは未対応のまま。v0.31・v0.35・v0.36・v0.37・v0.45・v0.76・v0.101・v0.119 の節の「相手のワザとして使うのは未対応」の記述のうち、この 4 つの要素の分は、この版で使えるようになった（古い節は書きかえていない）。文書: [copied-lasting-effects-v0.279.md](copied-lasting-effects-v0.279.md)
- v0.280（2026-12-20。0.280.0）: リポジトリの外の検証の証跡の場所を、環境変数 `KYUURA_EXTERNAL_ROOT`（なければリポジトリの親のフォルダ）の下にした（`scripts/build_play_policy_family_plan.py` の `OBSERVATION_PATH`・`scripts/build_stop_policy_classification.py` の `TOOL_EVIDENCE_ROOT`・`tests/test_verification_ai_er9_evidence.py` の `EVIDENCE`。今までは `C:/dev/...` の固定のパス）。停止の方針の台帳の `evidence.tool_evidence_root` は `$KYUURA_EXTERNAL_ROOT/kyuura-engine-verification` と記録する。エンジンの動作・規約・書き出しの形は変えていない。文書: [external-paths-v0.280.md](external-paths-v0.280.md)
- v0.281（2026-12-20。0.281.0）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたとき（`UNRESOLVED_DARK_PULSE_TIMING`。DP1 の 1 つの経路。決定用の一覧 play-stop-decision-sheet-v0.280.md の F1）のプレイ用の続行規約 `PC-DARK-PULSE-VOIDED-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR32@1`（TR31@1 の 50 規約 + 1）に入れた（2026-12-20 の利用者の決定: 相手がダメージを受けない場面でも、コインは投げ、結果は使わない。公式の裁定・kyuura の研究上の解決ではない）。ダメージを無効にした箇所（`resolution.kernel.dark_pulse_voided`。経路 `voided_damage_element`）で、規約の記録のあとにコインを説明どおり投げ、結果の記録（`dark_pulse`）を書く。ダメージの計算には入れない。結果をそのワザの終わりまで持つこと・同じ力が 2 匹以上のときに v0.272 の規約をいっしょに当てることは実装の読み方。同じワザの 2 つめのダメージ・自分の場へのダメージ・2 段階までに 0 以下・受けないことになりうる・6 段階の順番・ワザの枠でないダメージは止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr32-v0.281.md](play-convention-tr32-v0.281.md)
- v0.282（2026-12-20。0.282.0）: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」（`UNSUPPORTED_COPIED_ATTACK`・`UNSUPPORTED_MIRROR_MOVE_ATTACK` の 1 つの経路。決定用の一覧 play-stop-decision-sheet-v0.280.md の G1）のプレイ用の続行規約 `PC-COPIED-SELF-ATTACK-LOCK-HELD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR33@1`（TR32@1 の 51 規約 + 1）に入れた（2026-12-20 の利用者の決定: 効果は写したポケモンが持ち、次の自分の番、そのワザを写して使うこともできない。公式の裁定・kyuura の研究上の解決ではない）。写すときの確かめ（`resolution.programs.SelfAttackLock` の `copy_problem`。経路 `copied_self_attack_lock`）で規約があれば選べるようにし、効果は写したワザを印刷したカードの id とワザの位置で持つ（v0.49 の `attack_card`）。効果がはたらく番は、そのワザを写すときに選べない（`copy_status`）。規約を当てた記録の項目に `copied` を足した。使えなくなるのが別のワザ（「きあいいっぱつ」）・ほかの未対応の要素・選べるワザがほかにない（HC9）・「オウムがえし」で同じワザを受けていた（MM2）場面は止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr33-v0.282.md](play-convention-tr33-v0.282.md)
- v0.283（2026-12-20。0.283.0）: 1 つのワザで 2 匹以上の［とうめい］のポケモンがダメージ・効果を受けるとき（`UNRESOLVED_TRANSPARENCY_COIN_ORDER`。T27。決定用の一覧 play-stop-decision-sheet-v0.280.md の F10 のうち T27）のプレイ用の続行規約 `PC-TRANSPARENCY-COIN-BOARD-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR34@1`（TR33@1 の 52 規約 + 1）に入れた（2026-12-20 の利用者の決定: バトル場 → ベンチの並びの順に投げる。公式の裁定・kyuura の研究上の解決ではない）。止める箇所（`resolution.kernel._evasion_order_continue`）で、処理の順が同じ持ち主の場の並びの順と同じときだけ、規約の記録を書いて続ける。違う順・持ち主の違うポケモンの場面は止まるまま。F10 のほかのコード（C34・C35・P32）は別の版で入れる。既定の集合・既存の集合は変えていない。文書: [play-convention-tr34-v0.283.md](play-convention-tr34-v0.283.md)
- v0.284（2026-12-20。0.284.0）: 同じきぜつの処理で、きぜつしたときに使える特殊能力（ふしちょう）の候補が 2 つ以上あるとき（`UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER`。P32。決定用の一覧 play-stop-decision-sheet-v0.280.md の F10 のうち P32）のプレイ用の続行規約 `PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR35@1`（TR34@1 の 53 規約 + 1）に入れた（2026-12-20 の利用者の決定: 持ち主のプレイヤーが順番を選ぶ。公式の裁定・kyuura の研究上の解決ではない）。候補がどれも同じ持ち主のときだけ止めずに、サイド・勝ち負けのあと、持ち主が残りのカードから次に使うものを 1 枚選ぶ決定（`post_knockout_power`。続きの情報 `post_knockout_order`。選ばなければ残りを使わない）を出す。持ち主の違う候補の場面は止まるまま。F10 のほかのコード（C34・C35）は別の版で入れる。既定の集合・既存の集合は変えていない。文書: [play-convention-tr35-v0.284.md](play-convention-tr35-v0.284.md)
- v0.285（2026-12-20。0.285.0）: 1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき（`UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS`。C34・C35。決定用の一覧 play-stop-decision-sheet-v0.280.md の F10 のうち C34・C35）のプレイ用の続行規約 `PC-DAMAGE-TRIGGERS-OWNER-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR36@1`（TR35@1 の 54 規約 + 1）に入れた（2026-12-20 の利用者の決定: 持ち主のプレイヤーが順番を選ぶ。公式の裁定・kyuura の研究上の解決ではない）。ワザの枠のダメージの要素のあとの窓（`resolution.programs.fire_or_suspend`）で、同じ持ち主の効果が 2 つ以上・効果を持つポケモンが重ならず・この枠でまだ効果を処理していないときだけ、持ち主に次に処理する効果を持つポケモンを選ぶ新しいワザの途中の決定（`deferred_order`）を出し、選んだ順に処理する（`programs.fire_ordered`。効果の決定をまたぐときは残りを運ぶ。枠の値 `ordering`）。持ち主の違う効果・1 匹に 2 つ以上の効果・前の窓のあとの窓・返すダメージの枠・ワザの実装の途中の窓は止まるまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr36-v0.285.md](play-convention-tr36-v0.285.md)
- v0.286（2026-12-20。0.286.0）: ［へんしょく］で変えた色がいつまで続くか（`UNRESOLVED_SHIFT_COLOR_DURATION`。VS1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F3）のプレイ用の続行規約 `PC-SHIFT-COLOR-KEEPS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR37@1`（TR36@1 の 55 規約 + 1）に入れた（2026-12-20 の利用者の決定: 場をはなれる・進化する・もう一度変えるまで続く。ベンチにもどったあと・力が消えているあいだも。公式の裁定・kyuura の研究上の解決ではない）。色の読み方（`effects.type_shift_determined`）で、いちばん上のカードが使ったときと同じ記録の色を、いつも決まって有効にする（`effects.shift_duration_continuation`。規約の記録は書かない）。［せんすい］・色マーカーといっしょの場面（CE1・CE2・CM1）は今のまま。既定の集合・既存の集合は変えていない。文書: [play-convention-tr37-v0.286.md](play-convention-tr37-v0.286.md)
- v0.287（2026-12-21。0.287.0）: 「いしなだれ」で、目安のダメージを受けた相手の対戦ポケモンを選べるか（`UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE`。SLD1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F4）のプレイ用の続行規約 `PC-CHOSEN-ACTIVE-EXTRA-DAMAGE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR38@1`（TR37@1 の 56 規約 + 1）に入れた（2026-12-21 の利用者の決定: 選べる。別の 10 ダメージとして受ける。公式の裁定・kyuura の研究上の解決ではない）。選ぶ要素の確かめ（`resolution.programs.AlsoTargetDamage.choice_problem`）で止めず、選んだら対戦ポケモンへのダメージの経路で別のダメージとして与え、その前に規約の記録を書く。既定の集合・既存の集合は変えていない。文書: [play-convention-tr38-v0.287.md](play-convention-tr38-v0.287.md)
- v0.288（2026-12-21。0.288.0）: 全体のテストを複数のプロセスで並べて実行する `tools/test_runner.py --jobs`（0 は CPU の数。分ける単位は収集した順で同じモジュールのテストが続く一まとまりで、モジュール・クラスの準備と後片づけは 1 つのプロセスの実行と同じ。fork を使うので Linux・macOS。テストは省かない）。`scripts/check_card_sources.py` の `play_text_targets`・`registered_cards` が、カードごとに登録表の全部を並べ直していた（カードの数の 2 乗）のを、登録表ごとのカード別の索引（`_registry_index`）にした（返す内容・並びは同じ）。エンジンの動作・規約・書き出しの形は変えていない。文書: [parallel-tests-v0.288.md](parallel-tests-v0.288.md)
- v0.289（2026-12-21。0.289.0）: こんらん状態のポケモンが、ワザを失敗させる効果（p.309 の手順 4）のコインでワザを失敗したとき（`UNRESOLVED_ATTACK_CHECK_CONFUSION`。AC6。決定用の一覧 play-stop-decision-sheet-v0.280.md の F5）のプレイ用の続行規約 `PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR39@1`（TR38@1 の 57 規約 + 1）に入れた（2026-12-20 の利用者の決定: こんらんのコインは投げない。公式の裁定・kyuura の研究上の解決ではない）。手順 4 のコインの前の確かめ（`resolution.flow._attack_check_failed`。規約は `effects.attack_check_confusion_continuation` で引く）で止めずにコインを投げ、「うら」ならワザは失敗し、`attack_failed` のあとに規約の記録を書く。「おもて」なら今までどおり手順 5 に進む（記録なし）。2 つ以上の手順 4 の効果（AC13）は止まるまま。既定の集合・既存の集合は変えていない。基点は 0.287.0（0.288.0 は並べてテストを実行する別の版）。文書: [play-convention-tr39-v0.289.md](play-convention-tr39-v0.289.md)
- v0.290（2026-12-21。0.290.0）: 時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザ（`TIMING_UNRESOLVED`）を、ワザを失敗させうるコイン（こんらん・相手のバトル場のベイビィポケモンのルール・p.309 の手順 4）のあるポケモンが使うとき（`UNRESOLVED_DISCARD_ENERGY_TIMING`。HC1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F7）のプレイ用の続行規約 `PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR40@1`（TR39@1 の 58 規約 + 1）に入れた（2026-12-20 の利用者の決定: はがすのはワザの効果で、どのコインでもワザが失敗したら、はがさない。公式の裁定・kyuura の研究上の解決ではない）。宣言のあとの確かめ（`resolution.programs.discard_timing_check`）で止めずにコインを投げ、ワザが失敗したら `resolution.flow` の 3 つの失敗の箇所で規約の記録を書く。失敗しなければ、はがす要素をワザの効果として処理する（記録なし）。相手のワザとして使うときの不足の読み・時点の決まっている要素・既定の集合・今までの集合は変えていない。ログの監査の規則 40。README の「現在の状態」で 0.289.0 の main の取り込みのときに落ちた 0.288.0 の行をもどした。文書: [play-convention-tr40-v0.290.md](play-convention-tr40-v0.290.md)
- v0.291（2026-12-21。0.291.0）: キョウ秘伝,変わり身の術の「相手がワザを使う時」の入れ替えと、ワザの要素より先に投げるコイン（ベイビィポケモンのルール・p.309 の手順 4・5・クチバシティジム・［XXXXX］）の順番（`UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER`。NT1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F8）のプレイ用の続行規約 `PC-NINJA-TRICK-BEFORE-ATTACK-COINS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR41@1`（TR40@1 の 59 規約 + 1）に入れた（2026-12-20 の利用者の決定: 入れ替えが先。コインはそのあと。公式の裁定・kyuura の研究上の解決ではない）。宣言のあと（`resolution.flow._attack_body`）に規約の記録を書き、入れ替えの決定（`ninja_trick`。続きの情報 `before_coins`・`coin_stadium`）を出す。答えのあと、入れ替えたあとの相手のバトル場でコインを投げ、ワザの要素を処理する（`resolution.flow._after_declaration`。入れ替えは聞き直さない）。コインのないときの入れ替え・XP1・既定の集合・今までの集合は変えていない。ログの監査の規則 41。文書: [play-convention-tr41-v0.291.md](play-convention-tr41-v0.291.md)
- v0.292（2026-12-21。0.292.0）: キョウ秘伝,変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどす効果で、変わり身の術もいっしょにもどすか、「バトル場をはなれた時、このカードをトラッシュする」にしたがってトラッシュするか（`UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON`。NT2。決定用の一覧 play-stop-decision-sheet-v0.280.md の F9）のプレイ用の続行規約 `PC-NINJA-TRICK-RETURNS-WITH-POKEMON@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR42@1`（TR41@1 の 60 規約 + 1）に入れた（2026-12-21 の利用者の決定: 変わり身の術もいっしょにもどす。公式の裁定・kyuura の研究上の解決ではない）。止めていた 3 か所（ワザの要素の問い `resolution.programs.ninja_trick_leave_question`・もどす処理の最後の確かめ `zones._ninja_trick_guard`・セキチクシティジムの選べるもの。規約は `effects.ninja_trick_returns_continuation` で引く）で止めず、もどすログの直前に規約の記録を書き（`zones._ninja_trick_record`）、変わり身の術を持ち主の山札・手札にもどす。バトル場からベンチにもどるときのトラッシュ・AL2・既定の集合・今までの集合は変えていない。ログの監査の規則 42。文書: [play-convention-tr42-v0.292.md](play-convention-tr42-v0.292.md)
- v0.293（2026-12-21。0.293.0）: フラッシュでおもてにした山札のカードを、いちばん上として見えないまま手札へ移す処理（上から 2 枚以上をまとめて引く・取る、山札の途中から取る）で、移す途中のおもてのカードを相手が見られるか（`UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE`。FU3。決定用の一覧 play-stop-decision-sheet-v0.280.md の F11）のプレイ用の続行規約 `PC-FACE-UP-DECK-TAKE-SHOWN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR43@1`（TR42@1 の 61 規約 + 1）に入れた（2026-12-21 の利用者の決定: 相手にも見えるものとして進める。公式の裁定・kyuura の研究上の解決ではない）。FU3 の 3 つの事例（引く前の確かめ `faceup.require_draw_through_face_up`・コマンドのあとの確かめ `faceup.command_problem`（決定への答えの HALTED・クイズなどの使う前の確かめも同じ確かめを使う）。規約は `faceup.hidden_take_continuation` で引く）で止めず、コマンドの終わりに、規約の記録と公開のログ `face_up_deck_taken`（移したカードの uid・カードの id）を書く（`faceup.settle`）。FU1・FU2・FU4〜FU6・取る前の観測・既定の集合・今までの集合は変えていない。ログの監査の規則 43。文書: [play-convention-tr43-v0.293.md](play-convention-tr43-v0.293.md)
- v0.294（2026-12-21。0.294.0）: きあいのハチマキの「相手のワザによるダメージで、…残りHPがなくなったとき、コインを投げる」を、残りHPがなくなったすぐあとに処理するか、きぜつの判定の時に処理するか（`UNRESOLVED_FOCUS_BAND_TIMING`。FB1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F2 のうち、きあいのハチマキの部分）のプレイ用の続行規約 `PC-FOCUS-BAND-COIN-AT-HP-ZERO@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR44@1`（TR43@1 の 62 規約 + 1）に入れた（2026-12-21 の利用者の決定: 残りHPがなくなった時点で投げる。v0.203 の読み方を広げる。公式の裁定・kyuura の研究上の解決ではない）。FB1 の 4 か所のうち、HP を変える前に止める 3 つの経路（ワザの要素の対象・さらにダメージを受ける・ダメージを与えたポケモンとして効果を受ける。`resolution.kernel.focus_band_timing` に経路を渡し、規約は `continuation_for_path` で引く）で止めず、規約の記録を書いて、その時点でハチマキのコインを投げる（`kernel.focus_band_now`）。ダメージカウンターの経路・TW1・KS1・既定の集合・今までの集合は変えていない。ログの監査の規則 44。文書: [play-convention-tr44-v0.294.md](play-convention-tr44-v0.294.md)
- v0.295（2026-12-21。0.295.0）: ［ときわたり］で山札にもどるのが、残りHPがなくなったすぐあとか、きぜつの判定の時か（`UNRESOLVED_TIME_TRAVEL_TIMING`。TW1。決定用の一覧 play-stop-decision-sheet-v0.280.md の F2 のうち、［ときわたり］の部分）のプレイ用の続行規約 `PC-TIME-TRAVEL-COIN-AT-HP-ZERO@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR45@1`（TR44@1 の 63 規約 + 1）に入れた（2026-12-21 の利用者の決定: 残りHPがなくなった時点で投げる。公式の裁定・kyuura の研究上の解決ではない）。TW1 で止める所のうち、ワザの要素の対象の経路（`resolution.programs` の `knocked_out` から `kernel.time_travel_timing` に経路を渡し、規約は `continuation_for_path` で引く）で止めず、きぜつの判定の窓と同じ確かめ（`flow.time_travel_checked`。TW2・持ち主の番・［ずらかる］は止める。このワザでもうきあいのハチマキのコインを投げたポケモンも TW2）のあと、規約の記録を書いて、その時点で［ときわたり］のコインを投げる（`flow.time_travel_flip`）。「おもて」で山札にもどったポケモンは、このワザの残りの要素の対象にならない。この番のきぜつの判定の窓では投げ直さない（`kernel.time_travel_flipped`。ログで確かめる）。ほかの経路・TW2・既定の集合・今までの集合は変えていない。ログの監査の規則 45。文書: [play-convention-tr45-v0.295.md](play-convention-tr45-v0.295.md)
- v0.296（2026-12-21。0.296.0）: 山札からベンチに出さなかったログ `bench_from_deck_declined` を出す 3 か所のうち、出さなかった理由 `reason` を書いていなかった 2 か所（`effects.py` の［マグネット］: 選べるものがあれば `declined`・なければ `no_target`。`resolution/programs.py` の山札から好きなだけベンチに出すワザ: いつも `declined`）に、v0.150 の理由を書く。理由がないと、観測が本人でない人の写しに空の `hidden` をつけ、監査（写しは記録と同じはず）と食い違った（v0.295 のやり直しの局で見つかった）。観測・監査の決まり・規約の集合は変えていない。文書: [bench-declined-reason-v0.296.md](bench-declined-reason-v0.296.md)
- v0.297（2026-12-21。0.297.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の［ふしぎなバリアー］（エリカのミニリュウ）の確かめで、ダメージを与えるポケモンが「たねポケモン」かを、エンジンと同じく説明の版で読む（監査の `basic_in_text`。v0.114 の GR-2000-P325-PRE-NEO-BABY・GR-2000-P315-EVOLVED-BABY。版はエンジンの登録 `effects.TEXT_ERAS`）。直す前は、今の姿のカードがたねポケモンのカードかだけで決めていたので、ベイビィポケモンのワザ・ベイビィから進化したたねポケモンのワザで、エンジンの記録と食い違った（0.296.0 の 297 局で 17 件・2 局）。エンジンの動作は変えていない。文書: [audit-barrier-baby-v0.297.md](audit-barrier-baby-v0.297.md)
- v0.298（2026-12-21。0.298.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の、タケシのイワーク（GD1-010）の「ちていいどう」の確かめで、続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合）の 0 匹の記録（`UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE`）があれば、ダメージを受けた控えが 0 匹でよい（記録は 1 つ・ワザを使ったプレイヤー・選べた数は相手の控えの数・ダメージなし）。直す前は、控えがいれば 1〜2 匹を求めていた（0.296.0 の 297 局で 5 件・2 局）。エンジンの動作は変えていない。文書: [audit-zero-bench-choice-v0.298.md](audit-zero-bench-choice-v0.298.md)
- v0.299（2026-12-21。0.299.0）: 観測の監査（`tests/log_audit.py` の `observation_problems`）で、`attach_energy_from_deck_none` の `reason` を誰が見てよいかを、エンジンの v0.150 の区別と同じに読む（監査が独立に持つ表 `PUBLIC_DECK_NONE_REASONS`。`attach_prevented`・`no_bench`・`no_heads`・`no_target`・`no_count` は全員、それ以外は本人だけ）。直す前は、どの理由も本人だけとしていた（0.296.0 の 297 局で 4 件・1 局）。エンジンの動作は変えていない。文書: [audit-deck-none-reason-v0.299.md](audit-deck-none-reason-v0.299.md)
- v0.300（2026-12-21。0.300.0）: ログの監査（`tests/log_audit.py` の `v113_problems`）の、デンリュウ（neo3-028）の「ゆうでん」の確かめで、目安のダメージの処理を、相手のバトルポケモンへのダメージ（`damage`）・防いだ出来事（`damage_prevented`）・受けなかった出来事（ダメージの `attack_evaded`）のどれか 1 つとし、最初のコインより前にあることを確かめる。直す前は `damage` だけを数え、防がれた場面を指摘した（0.296.0 の 297 局で 2 件・1 局）。エンジンの動作は変えていない。文書: [audit-prevented-guide-damage-v0.300.md](audit-prevented-guide-damage-v0.300.md)
- v0.301（2026-12-21。0.301.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の `bench_from_discard` の出どころに、やさしいキュウコン（neo4-018）の「むかえび」（v0.84。`BenchBabyOrBasicFromOwnDiscardAttack`。ワザを使ったプレイヤーが自分のトラッシュのベイビィ・たねポケモンを、カウンターなしで自分のベンチへ）を足し、`bench_from_discard_none` の確かめでは自分のトラッシュのベイビィポケモンも出せるカードとして数える。直す前は、出した出来事を出どころが合わないと指摘していた（0.296.0 の 297 局で 2 件・1 局）。エンジンの動作は変えていない。文書: [audit-welcome-fire-v0.301.md](audit-welcome-fire-v0.301.md)
- v0.302（2026-12-21。0.302.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、にげるときにトラッシュしたエネルギーの個数に、ログから組み立てた場ではたらいている、にげるプレイヤーの場のメガニウム（neo1-014）の［おいしげる］（`DoubleTypeEnergyCards`）を数えに入れる（にげるポケモンの今の色がその色ひとつなら、その色の基本エネルギーカード 1 枚が 2 個。色が決まらない・特殊エネルギー・［エネエネ］のカードがからめば確かめない）。直す前は基本エネルギーカードをいつも 1 個と数えていた（0.296.0 の 297 局で 1 件）。エンジンの動作は変えていない。文書: [audit-retreat-wild-growth-v0.302.md](audit-retreat-wild-growth-v0.302.md)
- v0.303（2026-12-21。0.303.0）: ログの監査（`tests/log_audit.py` の `log_problems` の `type_readings_now`）で、状態の規約集合に PC-SHIFT-COLOR-KEEPS@1（v0.286）があり、ログから組み立てた［へんしょく］の記録のカードが今のいちばん上のカードなら、変えた色だけを読み方にする（観測の監査の `_effective_from_state` と同じ条件）。直す前は、規約を選んだ対戦でも使った番のあとを 2 つの読み方にしていた（0.296.0 の 297 局で 1 件）。エンジンの動作は変えていない。文書: [audit-shift-color-keeps-v0.303.md](audit-shift-color-keeps-v0.303.md)
- v0.304（2026-12-21。0.304.0）: ログの監査（`tests/log_audit.py` の `_follows_declaration`・`_power_coin_follows`）で、続行規約 PC-POWER-ZERO-CARDS@1（v0.259）の記録（プレイヤー・ポケモンの番号が宣言・コインと同じ）を、特殊能力の宣言のすぐあとの処理の最初のログ・特殊能力のコインのすぐあとの結果として受け入れる（監査の `_power_zero_record`）。直す前は受け入れず、0.296.0 の 297 局で 39 件・18 局を指摘していた。記録の形は今までどおり `s2a_problems` が確かめる。エンジンの動作は変えていない。文書: [audit-power-zero-cards-v0.304.md](audit-power-zero-cards-v0.304.md)
- v0.305（2026-12-21。0.305.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の「ラッキーたまご」（PMCG6-075）の確かめで、もどした出来事のすぐ前に続行規約 PC-STATED-CARDS-SHORT@1（v0.257）の記録があり、プレイヤー・対象の持ち主・発生元・必要な数（説明の枚数）・選べる数（ログから組み立てた手札の枚数）・処理する数（もどした枚数）が合えば、説明の枚数より少なくてよい。直す前は説明の枚数だけを求めていた（0.296.0 の 297 局で 11 件・5 局）。エンジンの動作は変えていない。文書: [audit-lucky-egg-short-v0.305.md](audit-lucky-egg-short-v0.305.md)
- v0.306（2026-12-21。0.306.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の、ワザでトラッシュしたカードのタイプの確かめで、わるいヘルガー（neo4-229）の「じごくのほのお」（`DiscardTypeEnergyCardForBonus`）は、エンジンの v0.121 と同じくカードとしての種類・タイプで読む（基本エネルギーカードは印刷のタイプ、特殊エネルギーカードは出すエネルギーがどれもその 1 色のもの。悪エネルギー）。直す前は登録のタイプの基本エネルギーカードだけを認め、0.296.0 の 297 局で悪エネルギーのトラッシュ 4 件・4 局を指摘していた。エンジンの動作は変えていない。文書: [audit-dark-fire-card-v0.306.md](audit-dark-fire-card-v0.306.md)
- v0.307（2026-12-22。0.307.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の、ワザでトラッシュしたカードのタイプの確かめで、同じワザの宣言からトラッシュまでに続行規約 PC-TRANSFORM-ENERGY-ANY-COLOR@1（v0.275）の記録（プレイヤー・ポケモンの番号・ワザがトラッシュと同じ、要素が `discard_own_energy`、色が登録のタイプ）があれば、どの色の基本エネルギーカードでもよい（監査の `_transform_any_color`）。直す前は登録のタイプの基本エネルギーカードだけを認め、0.296.0 の 297 局で 4 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-transform-discard-v0.307.md](audit-transform-discard-v0.307.md)
- v0.308（2026-12-22。0.308.0）: ログの監査（`tests/log_audit.py` の `log_problems`）の「しんかのほうし」（neo3-007）の山札を切るログの確かめで、選んだポケモン・進化がなく、山札を切るのが 1 回で、その前に続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258）の記録がちょうど 1 つ（ワザを使ったプレイヤー。選べた数が場の候補の数で 1 以上）あれば受け入れる。直す前は 0.296.0 の 297 局で 1 件を指摘していた。これで 0.296.0 の 297 局の監査の指摘（最初は 87 件・35 局）はすべてなくなった。エンジンの動作は変えていない。文書: [audit-spore-zero-v0.308.md](audit-spore-zero-v0.308.md)
- v0.309（2026-12-22。0.309.0）: ワープポイント（PMCG6-080）の決定の確かめ（`effects.SwitchBothActivesTrainer.decision_problems`）で、相手プレイヤーの `trainer_effect_blocked`（相手の対戦ポケモンが［でんせつのからだ］で入れ替わらない。v0.117 の `legend_body_skip`）も、相手の側を終えた印として数える。直す前は、使ったプレイヤーの入れ替えの決定を「相手プレイヤーの入れ替えのまえに出ている」として `STATE_INTEGRITY` で止め、ワープポイントを使えなかった（0.308.0 の全デッキの対戦 2,144 局のうち 2 局）。処理の順番とログは変えていない。文書: [warp-point-legend-body-v0.309.md](warp-point-legend-body-v0.309.md)
- v0.310（2026-12-22。0.310.0）: 「ゆうでん」（neo3-028）の決定の確かめ（`effects.DamageThenCoinsAttachTypedEnergyFromDeck.decision_problems`）で、続行規約 PC-STATED-CARDS-SHORT@1（v0.257）の「あるだけ」を、選べる数が「おもて」の数より少なければ 0 枚もふくめて当てる（0 枚は 0〜0 枚。決定を出す側・はらだいこと同じ形）。直す前は 0 < 選べる数 のときだけで、0 枚の決定を `STATE_INTEGRITY` で止め、ワザを使えなかった（0.308.0 の全デッキの対戦 2,144 局のうち 2 局）。0 枚で規約の記録を書かない今の動作と、v0.257 の文書（記録は書く）の食い違いは変えていない。文書: [attract-current-zero-v0.310.md](attract-current-zero-v0.310.md)
- v0.311（2026-12-22。0.311.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、「しんかのうた」（neo4-090。`EachPlayerEvolutionSong`）の進化の処理（`evolve`・`evolve_from_deck_none`・`each_player_declined`）を、1 回のワザで 1 回までの確かめから外し、ワザを使ったプレイヤー → 相手の 1 回ずつとして確かめる。直す前は、おたがいの山札に進化カードがない場面を 0.308.0 の全デッキの対戦 2,144 局で 11 件・5 局指摘していた。エンジンの動作は変えていない。文書: [audit-evolution-song-v0.311.md](audit-evolution-song-v0.311.md)
- v0.312（2026-12-22。0.312.0）: 監査（`tests/log_audit.py`）で、「ふしぎなかおり」（SI-008）の 0 個を選んだ続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258）の記録を読む。`log_problems` は、記録が 1 つで、コインが「おもて」・とりのぞきなし・選べた数が 0 個でない組の数（`_heal_allocations`）なら受け入れる。`s2a_problems` は、使ったプレイヤーの 0 個の記録のすぐあとの、相手プレイヤーのとりのぞきを受け入れる（`_other_players_heal`）。直す前は 0.308.0 の全デッキの対戦 2,144 局で、ログの監査 6 件・5 局と、規約の記録の監査 1 件を指摘していた。エンジンの動作は変えていない。文書: [audit-aroma-zero-v0.312.md](audit-aroma-zero-v0.312.md)
- v0.313（2026-12-22。0.313.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、「テクスチャーマジック」（PR1-023。`ChangeWeaknessAndResistanceOptional`）の続く効果（`persistent_effect_added`）を、1 回のワザで 1 つまでの確かめから外し、相手の弱点 → 自分の抵抗力の 1 回ずつまで（0〜2 つ）として確かめる。直す前は、両方を変えた場面を 0.308.0 の全デッキの対戦 2,144 局で 3 件・3 局指摘していた。エンジンの動作は変えていない。文書: [audit-texture-magic-v0.313.md](audit-texture-magic-v0.313.md)
- v0.314（2026-12-22。0.314.0）: ログの監査（`tests/log_audit.py` の `entry_opportunity`）で、［てしたをよぶ］（PMCG4-053。`BenchBasicsFromDeckOnEntry`）は、続行規約 PC-POWER-ZERO-CARDS@1（v0.259）があり、ログから組み立てたベンチに空きがなければ、使う機会がないと読む。直す前は、使うかの答えがないことを 0.308.0 の全デッキの対戦 2,144 局で 5 件・1 局指摘していた。エンジンの動作は変えていない。文書: [audit-entry-bench-full-v0.314.md](audit-entry-bench-full-v0.314.md)
- v0.315（2026-12-22。0.315.0）: 規約の記録の監査（`tests/log_audit.py` の `s2a_problems` の 22）で、防がれた効果のログ（`effect_prevented`）がコインの面と合うかを、印刷の文面が「おもて」と「うら」で別の特殊状態を書くワザ（「きけんなはり」PMCG6-001）は、その面の特殊状態で確かめる（`_prevented_side_matches`）。ほかのワザは今までどおり「おもて」だけ。直す前は、0.308.0 の全デッキの対戦 2,144 局で 2 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-prevented-tails-v0.315.md](audit-prevented-tails-v0.315.md)
- v0.316（2026-12-22。0.316.0）: ログの監査（`tests/log_audit.py`）で、「ゆうでん」（neo3-028）と「たつまき」（neo3-020）の処理した枚数を、続行規約 PC-STATED-CARDS-SHORT@1（v0.257）の記録があれば、記録の処理した数で確かめる（`_stated_short_processed`。使ったプレイヤー・発生元・必要な数が合うとき）。直す前は、0.308.0 の全デッキの対戦 2,144 局で 2 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-attack-stated-short-v0.316.md](audit-attack-stated-short-v0.316.md)
- v0.317（2026-12-22。0.317.0）: ログの監査（`tests/log_audit.py` の `_follows_declaration`）で、［おたけび］（neo3-010）の宣言のすぐあとの続行規約 PC-DISCARD-DECK-SHORT@1（v0.256）の記録（発生元・プレイヤー・山札の持ち主・必要な数が合うとき）を、処理の最初のログとして受け入れる。直す前は、0.308.0 の全デッキの対戦 2,144 局で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-howl-deck-short-v0.317.md](audit-howl-deck-short-v0.317.md)
- v0.318（2026-12-22。0.318.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、「あたためる」（neo4-019。`ChooseBenchThenAttachFromDeck`）の `attach_energy_from_deck_none`（`no_candidates`）のあとに山札を切るログがなければ、山札が 0 枚のはずとして覚え（`empty_decks`）、山札にカードがもどりうるログの前にそのプレイヤーが引いたら指摘する。直す前は、0.308.0 の全デッキの対戦 2,144 局で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-warm-up-empty-deck-v0.318.md](audit-warm-up-empty-deck-v0.318.md)
- v0.319（2026-12-22。0.319.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、交代（`promote_active`）で出たポケモンが、すぐあとの［まきびし］（neo2-044）のダメージで HP 以上になったきぜつ（`timing` が `power`。v0.87）を受け入れる。直す前は、0.308.0 の全デッキの対戦 2,144 局で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-promotion-spikes-ko-v0.319.md](audit-promotion-spikes-ko-v0.319.md)
- v0.320（2026-12-22。0.320.0）: ログの監査（`tests/log_audit.py` の `v126_problems`）で、フラッシュ（ES2-035）の並べかえの順（相手 → 使ったプレイヤー）の使ったプレイヤーを、錯乱ジム（PMCG5-087）で借りて使ったときは借りたプレイヤーと読む。直す前は、0.308.0 の全デッキの対戦 2,144 局で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-flash-chaos-gym-v0.320.md](audit-flash-chaos-gym-v0.320.md)
- v0.321（2026-12-22。0.321.0）: ログの監査（`tests/log_audit.py` の `log_problems`）で、サカキ（PMCG6-095）の許可（`evolution_permission`）を、同じ番に同じポケモンへ 2 回出してもよいとする。1 枚の使用で許可のログが 2 つ続くことは、今までどおり指摘する。直す前は、0.308.0 の全デッキの対戦 2,144 局で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-giovanni-twice-v0.321.md](audit-giovanni-twice-v0.321.md)
- v0.322（2026-12-22。0.322.0）: v0.257 の文書（1.2 節）の訂正。続行規約 PC-STATED-CARDS-SHORT@1 で山札から選び出す効果の選べるカードが 0 枚のとき、ワザ（てじな・ゆうでん・はらだいこ）は規約の記録を書かず（規約のない集合でも、対象がないとして同じに進む）、エネルギーアークは書く（規約のない集合では止まる）。今の動作をテストにした。エンジンの動作は変えていない。文書: [stated-short-zero-record-v0.322.md](stated-short-zero-record-v0.322.md)
- v0.323（2026-12-22。0.323.0）: 写したワザで変身のもとがきぜつして姿がもどったポケモンを、同じきぜつの処理で同時に「きぜつ」させ（`flow.transform_reverted_with`）、きぜつのあとの交代で出して変身したポケモンは出したすぐあとに「きぜつ」させる（`flow.transform_promoted_knockout`。ログの `timing` は `transform`）。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR46@1`（`CS-KYUURA-PLAY-TR45@1` の 64 規約のうち、`PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1` をこの規約に入れかえた 64 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr46-v0.323.md](play-convention-tr46-v0.323.md)
- v0.324（2026-12-22。0.324.0）: 期間のある、場の特殊能力を止めるワザの効果（やみのはどう・モクモク）の間に、特殊能力を持つポケモンを場に出す・進化させるのを止めず、そのポケモンの特殊能力も止める（`effects.field_suppression_entry_lookup`・`note_field_suppression_entry`）。停止コード `UNRESOLVED_DARK_WAVE_NEW_POKEMON`（DW1）のプレイ用の続行規約 `PC-FIELD-SUPPRESSION-NEW-POKEMON@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR47@1`（`CS-KYUURA-PLAY-TR46@1` の 64 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr47-v0.324.md](play-convention-tr47-v0.324.md)
- v0.325（2026-12-22。0.325.0）: ワザの途中で相手の対戦ポケモンが場をはなれた（`res.secret_lost`。エンテイ PF2-008 の［はしりさる］・おもてにしてトラッシュしたうらのカード）あとの、ワザの残りの要素を直した。相手のエネルギーのトラッシュ・つけ替え・入れ替え・山札にもどす要素は、対象がいないとして何もしない（直す前は内部エラー）。残りの要素の決定を待つあいだ、相手のバトル場が空でも状態の確かめで止めない（`engine._lost_opponent_active`。直す前は `STATE_INTEGRITY`）。既定の集合もふくめて起こっていた。文書: [lost-target-decision-v0.325.md](lost-target-decision-v0.325.md)
- v0.326（2026-12-22。0.326.0）: 相手のワザのダメージで残りHPが「10」になり、ワザの残りの要素があるとき、［ずらかる］をその時点ではたらかせる（`kernel.settle_scram`）。もどったポケモンは、残りの要素では対象がいない扱い（`res.secret_lost`）。停止コード `UNRESOLVED_SCRAM_TIMING#command`（SC1）のプレイ用の続行規約 `PC-SCRAM-AT-REMAINING-HP@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR48@1`（`CS-KYUURA-PLAY-TR47@1` の 65 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr48-v0.326.md](play-convention-tr48-v0.326.md)
- v0.327（2026-12-22。0.327.0）: ログの項目に list を書いていた 3 か所を tuple に直した（続行規約 PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1・PC-PREVENTED-COIN-DAMAGE-FLIPPED@1 の記録の `pokemon_ids`、［アレルギーほうし］の `discard_protected` の `protected_by`）。直す前は、そのログを書いたあとの状態を `snapshot.save_snapshot` で保存できなかった（`SnapshotSaveError`。`unrepresentable_value`）。対戦の進み方は変えていない。文書: [log-list-snapshot-v0.327.md](log-list-snapshot-v0.327.md)
- v0.328（2026-12-22。0.328.0）: 先に選んだ 1 匹がダメージを受けないとき、そのダメージだけを決めるコイン（「ロングショット」など。`programs.TargetDamage`）を投げ、結果は使わない。v0.269 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_COIN_DAMAGE`（v0.4b）のプレイ用の続行規約 `PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR49@1`（`CS-KYUURA-PLAY-TR48@1` の 66 規約のうち、`PC-PREVENTED-COIN-DAMAGE-FLIPPED@1` をこの規約に入れかえた 66 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr49-v0.328.md](play-convention-tr49-v0.328.md)
- v0.329（2026-12-22。0.329.0）: p.309 の手順 4 の効果（「スミをかける」・「オクタンほう」・「すなかけ」など）を 2 つ以上受けたポケモンのワザを止めず、効果ごとに 1 枚ずつ、受けた順にコインを投げる（`flow._attack_check_failed`）。最初の「うら」でワザは失敗し、残りは投げない。停止コード `UNRESOLVED_MULTIPLE_ATTACK_CHECKS`（AC13）のプレイ用の続行規約 `PC-ATTACK-CHECKS-ONE-COIN-EACH@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR50@1`（`CS-KYUURA-PLAY-TR49@1` の 66 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr50-v0.329.md](play-convention-tr50-v0.329.md)
- v0.330（2026-12-22。0.330.0）: ［へんしん］のメタモンの基本エネルギーカードを、必要なエネルギーに無色がまじるワザの多い「○」エネルギーの数（`programs.ExtraEnergyMixed`）でも、どの色としても数える。v0.275 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR51@1`（`CS-KYUURA-PLAY-TR50@1` の 67 規約のうち、`PC-TRANSFORM-ENERGY-ANY-COLOR@1` をこの規約に入れかえた 67 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr51-v0.330.md](play-convention-tr51-v0.330.md)
- v0.331（2026-12-22。0.331.0）: オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・手順 4 のコインの効果（1 つだけのとき）を 1 度だけ与える（`programs.ReflectedPoison`・`ReflectedOpponentLock`）。量・長さは受けたワザの登録の要素どおり。v0.278 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR52@1`（`CS-KYUURA-PLAY-TR51@1` の 67 規約のうち、`PC-MIRROR-MOVE-REFLECT-ONCE@1` をこの規約に入れかえた 67 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr52-v0.331.md](play-convention-tr52-v0.331.md)
- v0.332（2026-12-22。0.332.0）: 「きぜつ」しない効果（`state.KnockOutSurvival`）のポケモンが、残りHPをなくしたワザの残りの要素の対象になるとき、止めずに、その時点で残りHPを「10」にする（`kernel.knockout_survival_now`）。要素は残りHP「10」のポケモンに当たる。停止コード `UNRESOLVED_KO_SURVIVAL_TIMING`（KS1）のプレイ用の続行規約 `PC-KO-SURVIVAL-AT-HP-ZERO@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR53@1`（`CS-KYUURA-PLAY-TR52@1` の 67 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H9 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr53-v0.332.md](play-convention-tr53-v0.332.md)
- v0.333（2026-12-22。0.333.0）: ワザの要素が、ワザを使ったポケモンについている「○」エネルギーカードを数える・選ぶとき、その色を出せるレインボーエネルギーも入れる（`programs.rainbow_as_typed`・`effects.rainbow_as_typed_recorded`）。停止コード `UNRESOLVED_RAINBOW_ENERGY_TYPE`（RB1）のプレイ用の続行規約 `PC-RAINBOW-AS-TYPED-OWN-CARD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR54@1`（`CS-KYUURA-PLAY-TR53@1` の 68 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H10 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr54-v0.333.md](play-convention-tr54-v0.333.md)
- v0.334（2026-12-22。0.334.0）: ［とうめい］の「おもて」のあと、「おもて」と「うら」で別の特殊状態にするコイン（`programs.Status` の `otherwise`）を止めずに投げ、結果は使わない。v0.270 の規約と入れかえた。停止コード `UNRESOLVED_EVADED_EFFECT_COIN`（T19b）のプレイ用の続行規約 `PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR55@1`（`CS-KYUURA-PLAY-TR54@1` の 69 規約のうち、`PC-EVADED-EFFECT-COIN-FLIPPED@1` をこの規約に入れかえた 69 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr55-v0.334.md](play-convention-tr55-v0.334.md)
- v0.335（2026-12-22。0.335.0）: ちょうどの枚数を見て並べかえるワザ（`programs.ArrangeDeckTop` の `exact`）で、山札が足りないときに止めず、あるだけ見て並べかえる。0 枚なら見ない。停止コード `UNRESOLVED_ATTACK_DECK_TOP_SHORT`（LT1）のプレイ用の続行規約 `PC-ARRANGE-DECK-TOP-SHORT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR56@1`（`CS-KYUURA-PLAY-TR55@1` の 69 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H11 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr56-v0.335.md](play-convention-tr56-v0.335.md)
- v0.336（2026-12-22。0.336.0）: はなれさせる部分だけを決める、その要素のコイン（`programs._leave_prevented`）を止めずに投げる。どちらの面でも、はなれない。停止コード `UNRESOLVED_LEAVE_LOCK_NO_EFFECT`（AL2）のプレイ用の続行規約 `PC-LEAVE-LOCKED-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR57@1`（`CS-KYUURA-PLAY-TR56@1` の 70 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H12 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr57-v0.336.md](play-convention-tr57-v0.336.md)
- v0.337（2026-12-22。0.337.0）: ワザのあとのきぜつの判定で、候補が同じ対戦ポケモンのきあいのハチマキ 1 つと学習装置だけなら、止めずに、きあいのハチマキ → 学習装置の順に処理する（`flow.band_before_exp_all`）。停止コード `UNRESOLVED_KO_PREVENTION_ORDER`（G40・G16）のプレイ用の続行規約 `PC-FOCUS-BAND-BEFORE-EXP-ALL@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR58@1`（`CS-KYUURA-PLAY-TR57@1` の 71 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H13 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr58-v0.337.md](play-convention-tr58-v0.337.md)
- v0.338（2026-12-22。0.338.0）: 自分の側からとりのぞいて相手にのせるワザ（`programs.ShiftCountersToOpponent`）で、相手が受けないときに止めず、自分の側だけとりのぞく。停止コード `UNRESOLVED_COUNTER_TRANSFER_PROTECTED`（CX1）のプレイ用の続行規約 `PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR59@1`（`CS-KYUURA-PLAY-TR58@1` の 72 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の H14 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr59-v0.338.md](play-convention-tr59-v0.338.md)
- v0.339（2026-12-22。0.339.0）: 変身したメタモンが、自分のエネルギーカードをトラッシュするワザを使ったとき、決定の確かめ（`effects.attached_basic_energy`）も TE1 の続行規約の記録を見る。直す前は「ゴミあさり」などで `STATE_INTEGRITY` になっていた。TR28 からの集合だけで起こっていた。文書: [transform-discard-options-v0.339.md](transform-discard-options-v0.339.md)
- v0.340（2026-12-22。0.340.0）: 1 つのワザの［とうめい］の結果（T4）を、決定をはさんでも必ず運ぶ（`AttackRun.suspend` の `frame` の `reception`。結果があるときだけ書く）。直す前は、カツラのヒトカゲの「メラメラ」で、同じ相手のコインを 2 回投げていた。既定の集合でも起こっていた。文書: [transparency-once-across-decision-v0.340.md](transparency-once-across-decision-v0.340.md)
- v0.341（2026-12-22。0.341.0）: ログの監査で、山札の基本エネルギーカードが足りないときの「てじな」「はらだいこ」を受け入れる。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 3 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-stated-short-from-deck-v0.341.md](audit-stated-short-from-deck-v0.341.md)
- v0.342（2026-12-22。0.342.0）: ログの監査で、ベイビィポケモンのルールのコインで失敗したワザを受け入れる。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 8 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-baby-rule-failed-attack-v0.342.md](audit-baby-rule-failed-attack-v0.342.md)
- v0.343（2026-12-22。0.343.0）: ログの監査で、相手のワザを写して使ったダメージにはたらく［ぼうぎょかふん］を受け入れる。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 2 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-copied-attack-powder-v0.343.md](audit-copied-attack-powder-v0.343.md)
- v0.344（2026-12-22。0.344.0）: ログの監査で、［エナジーしんか］を使わないと答えたあとの、レインボーエネルギーのダメージを受け入れる。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 2 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-declined-reaction-energy-v0.344.md](audit-declined-reaction-energy-v0.344.md)
- v0.345（2026-12-22。0.345.0）: ログの監査で、まきちらせ!ベトベトガスのあいだは、「にげる」エネルギーを変える特殊能力を数えない。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 3 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-goop-gas-retreat-v0.345.md](audit-goop-gas-retreat-v0.345.md)
- v0.346（2026-12-22。0.346.0）: ログの監査で、「あらいながす」が自分の控えポケモンのエネルギーカードをトラッシュすることを受け入れる。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 21 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-wash-own-bench-v0.346.md](audit-wash-own-bench-v0.346.md)
- v0.347（2026-12-22。0.347.0）: ログの監査で、「どくをだす」の効果が返す控えへのダメージを、使ったワザの要素に数えない。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 3 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-secrete-poison-counter-v0.347.md](audit-secrete-poison-counter-v0.347.md)
- v0.348（2026-12-22。0.348.0）: ログの監査で、「サイコキッス」で山札にもどした特殊エネルギーカードを、ついているカードから取りのぞく。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 2 件・2 局を指摘していた。エンジンの動作は変えていない。文書: [audit-energy-to-deck-v0.348.md](audit-energy-to-deck-v0.348.md)
- v0.349（2026-12-22。0.349.0）: 規約の記録の監査で、「おもて」と「うら」で別の特殊状態にするワザの、書き方の違う文面を読む。0.338.0 の、新しい組での全デッキの対戦（2,144 局）で 1 件・1 局を指摘していた。エンジンの動作は変えていない。文書: [audit-either-condition-texts-v0.349.md](audit-either-condition-texts-v0.349.md)
- v0.350（2026-12-22。0.350.0）: ミュウの「サイコデュープ」で、必要なエネルギーを、ほかの条件より先に確かめる（`programs.CopyChosenAttack.choice_status`）。直す前は、払えない「かえんほうしゃ」を HC9 で止めていた。0.349.0 の決定用の一覧（J1〜J15）を加えた。文書: [combined-cost-before-conditions-v0.350.md](combined-cost-before-conditions-v0.350.md)
- v0.351（2026-12-22。0.351.0）: ポケモンチェックの 1 の「指示されたこと」が悪エネルギーの効果だけのとき（`procedures._pokemon_check_plan`）、両方のきぜつで対戦を止めず、「どく」まで終えてから同時のきぜつとして処理する。停止コード `UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`（ポケモンチェックの両方のきぜつ）のプレイ用の続行規約 `PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR60@1`（`CS-KYUURA-PLAY-TR59@1` の 73 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr60-v0.351.md](play-convention-tr60-v0.351.md)
- v0.352（2026-12-22。0.352.0）: トレーナー・宣言する特殊能力の処理の終わり（`effects.release_frozen_forms` の `effect_end`）と、ポケモンチェックでの変身のもとのきぜつ（`flow._pokemon_check`）で、TK1 で止めずに「きぜつ」させる。v0.323 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR61@1`（`CS-KYUURA-PLAY-TR60@1` の 74 規約のうち、`PC-TRANSFORM-CHANGE-KNOCKOUT@1` をこの規約に入れかえた 74 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr61-v0.352.md](play-convention-tr61-v0.352.md)
- v0.353（2026-12-22。0.353.0）: 「おいうち」のダメージが、入れ替えの前と後で違うとき（`engine._retreat_reaction_check`）、RR1 で止めずに、入れ替えのあとにベンチで受ける。停止コード `UNRESOLVED_RETREAT_REACTION_TIMING`（RR1）のプレイ用の続行規約 `PC-PURSUIT-AFTER-SWITCH@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR62@1`（`CS-KYUURA-PLAY-TR61@1` の 74 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J13 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr62-v0.353.md](play-convention-tr62-v0.353.md)
- v0.354（2026-12-22。0.354.0）: 残りHPが「10」のまま力がもどった［ずらかる］（SC2）で止めず、はたらかせない。残りHPが変わってからもう一度「10」になれば、はたらく（`effects.scram_passed`）。停止コード `UNRESOLVED_SCRAM_POWER_RESTORED`（SC2）のプレイ用の続行規約 `PC-SCRAM-NOT-ON-POWER-RETURN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR63@1`（`CS-KYUURA-PLAY-TR62@1` の 75 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J14 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr63-v0.354.md](play-convention-tr63-v0.354.md)
- v0.355（2026-12-22。0.355.0）: ［きせきのかぜ］のあいだのミラクルエネルギー（MEW1）で止めず、つけた番の終わりにもトラッシュしない。残したカードは、風が止んだあとの番の終わりにもトラッシュしない（`effects.miracle_kept`）。停止コード `UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND`（MEW1）のプレイ用の続行規約 `PC-MIRACLE-ENERGY-KEPT-UNDER-WIND@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR64@1`（`CS-KYUURA-PLAY-TR63@1` の 76 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J15 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr64-v0.355.md](play-convention-tr64-v0.355.md)
- v0.356（2026-12-22。0.356.0）: 「かみなりショック」の目安のダメージと「それぞれ20ダメージ」（HR1）を、止めずに別々のダメージとして計算する。「ダメージを受けたとき」の効果も、ダメージごとにはたらく。停止コード `UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS`（HR1）のプレイ用の続行規約 `PC-MARKED-DEFENDER-DAMAGES-SEPARATE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR65@1`（`CS-KYUURA-PLAY-TR64@1` の 77 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr65-v0.356.md](play-convention-tr65-v0.356.md)
- v0.357（2026-12-22。0.357.0）: ワザの説明が、ワザを使うポケモンについている「○」エネルギーの数を数えるとき（`programs.transform_energy_question` の `cards=False`）、レインボーエネルギーも 1 個として数える。v0.333 の規約と入れかえた。停止コード `UNRESOLVED_RAINBOW_ENERGY_TYPE`（RB1）のプレイ用の続行規約 `PC-RAINBOW-AS-TYPED-OWN-ENERGY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR66@1`（`CS-KYUURA-PLAY-TR65@1` の 78 規約のうち、`PC-RAINBOW-AS-TYPED-OWN-CARD@1` をこの規約に入れかえた 78 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr66-v0.357.md](play-convention-tr66-v0.357.md)
- v0.358（2026-12-22。0.358.0）: ［とうめい］の「おもて」のあと、2 つ以上の特殊状態だけを決めるワザ全体のコインと、受けるダメージの決まった「どく」のコインを止めずに投げ、結果は使わない。v0.334 の規約と入れかえた。停止コード `UNRESOLVED_EVADED_EFFECT_COIN`（T19b）のプレイ用の続行規約 `PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR67@1`（`CS-KYUURA-PLAY-TR66@1` の 78 規約のうち、`PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1` をこの規約に入れかえた 78 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr67-v0.358.md](play-convention-tr67-v0.358.md)
- v0.359（2026-12-22。0.359.0）: ［だつりょくえき］を処理する時点で、ダメージを与えたポケモンが HP 以上のダメージを受けていても（DR8）止めず、説明どおり処理する。停止コード `UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT`（DR8）のプレイ用の続行規約 `PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR68@1`（`CS-KYUURA-PLAY-TR67@1` の 78 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J9 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr68-v0.359.md](play-convention-tr68-v0.359.md)
- v0.360（2026-12-22。0.360.0）: 条件を書かない写すワザで、写したワザの「はがして手札にもどす」カードがないとき（`programs.ReturnOwnEnergyToHand`）、HC9 で止めずに、ワザを失敗にする。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR69@1`（`CS-KYUURA-PLAY-TR68@1` の 79 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J10 の選び直した案）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr69-v0.360.md](play-convention-tr69-v0.360.md)
- v0.361（2026-12-22。0.361.0）: 「みずかき」（`programs.EachPlayerLooksTakesBasicEnergy`）で、山札が足りないときに止めず、あるだけ見る。0 枚のプレイヤーは何もしない。v0.335 の規約と入れかえた。停止コード `UNRESOLVED_ATTACK_DECK_TOP_SHORT`（LT1）のプレイ用の続行規約 `PC-ATTACK-DECK-TOP-SHORT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR70@1`（`CS-KYUURA-PLAY-TR69@1` の 80 規約のうち、`PC-ARRANGE-DECK-TOP-SHORT@1` をこの規約に入れかえた 80 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr70-v0.361.md](play-convention-tr70-v0.361.md)
- v0.362（2026-12-22。0.362.0）: 同じワザの効果で入れ替わった 2 匹がどちらも［とうめい］を持つとき（T27。`kernel._evasion_order_continue`）、止めずに、受ける順にコインを投げる。v0.283 の規約と入れかえた。停止コード `UNRESOLVED_TRANSPARENCY_COIN_ORDER`（T27）のプレイ用の続行規約 `PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR71@1`（`CS-KYUURA-PLAY-TR70@1` の 80 規約のうち、`PC-TRANSPARENCY-COIN-BOARD-ORDER@1` をこの規約に入れかえた 80 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr71-v0.362.md](play-convention-tr71-v0.362.md)
- v0.363（2026-12-22。0.363.0）: まきちらせ!ベトベトガスの効果の間に、特殊能力を持つポケモンを場に出す・進化させる場面（GG1）で止めず、そのポケモンの特殊能力は止まらない（`continuous.goop_gas_stops`）。停止コード `UNRESOLVED_GOOP_GAS_NEW_POKEMON`（GG1）のプレイ用の続行規約 `PC-GOOP-GAS-IN-PLAY-AT-USE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR72@1`（`CS-KYUURA-PLAY-TR71@1` の 80 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J11 の案 B（書き落としていた記録を加えて聞き直した））で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr72-v0.363.md](play-convention-tr72-v0.363.md)
- v0.364（2026-12-22。0.364.0）: 「オウムがえし」（`programs.RepeatReceivedAttack`）で、出すワザのみたさないものが、使うための条件だけのとき（MM2）、止めずに出す。v0.266 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS`（MM2）のプレイ用の続行規約 `PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR73@1`（`CS-KYUURA-PLAY-TR72@1` の 81 規約のうち、`PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1` をこの規約に入れかえた 81 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr73-v0.364.md](play-convention-tr73-v0.364.md)
- v0.365（2026-12-22。0.365.0）: ［へんしん］のメタモンが［ばける］を持つカードの姿になるのを（TF1）止めず、写した［ばける］の使用は使えない操作とする。停止コード `UNRESOLVED_TRANSFORM_COPIED_POWER`（TF1）のプレイ用の続行規約 `PC-COPIED-SHAPESHIFT-NOT-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR74@1`（`CS-KYUURA-PLAY-TR73@1` の 81 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J12 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr74-v0.365.md](play-convention-tr74-v0.365.md)
- v0.366（2026-12-22。0.366.0）: ［おとしあな］のダメージの前に、使える［ベンチガード］があれば、使うかを聞く（SH1。`movement.sinkhole_damage`）。厳密側の停止コードは、未対応の `UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK` から SH1 に変えた。停止コード `UNRESOLVED_SINKHOLE_TIMING`（SH1）のプレイ用の続行規約 `PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR75@1`（`CS-KYUURA-PLAY-TR74@1` の 82 規約 + 1）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J16 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr75-v0.366.md](play-convention-tr75-v0.366.md)
- v0.367（2026-12-22。0.367.0）: 「オウムがえし」（`programs.ReflectCheck`）で、受けるワザのダメージが増える効果も 1 度だけ与える（OM1）。v0.331 の規約と入れかえた。厳密側の停止コードは、未対応の `UNSUPPORTED_MIRROR_MOVE_EFFECT` から OM1 に変えた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR76@1`（`CS-KYUURA-PLAY-TR75@1` の 83 規約のうち、`PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1` をこの規約に入れかえた 83 規約）に入れた。2026-12-22 の利用者の決定（決定用の一覧の J17 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr76-v0.367.md](play-convention-tr76-v0.367.md)
- v0.368（2026-12-23。0.368.0）: 返すダメージの枠の「ダメージの要素のあと」の窓（`kernel.fire_returned`）でも、送る効果を持ち主が選んだ順に処理する（C34・C35）。v0.285 の規約と入れかえた。枠の残りは、決定の続きの情報の `returned` で運ぶ。停止コード `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS`（C34・C35）のプレイ用の続行規約 `PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR77@1`（`CS-KYUURA-PLAY-TR76@1` の 83 規約のうち、`PC-DAMAGE-TRIGGERS-OWNER-ORDER@1` をこの規約に入れかえた 83 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の J18 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr77-v0.368.md](play-convention-tr77-v0.368.md)
- v0.369（2026-12-23。0.369.0）: 「ダメージを受けたとき」の窓（`kernel.fire_pending`）で、同じ効果をダメージごとに処理する途中に決定で止まるとき、残りを続きの情報（`pending`・`repeating`）で運ぶ。直す前は、v0.356 の規約（HR1）の場面で、決定のあとに 2 回目の効果を失っていた。`CS-KYUURA-PLAY-TR77@1` では、「どくをだす」が 2 回はたらき控えの効果が 2 つ以上ある場面も進む。文書: [repeated-damage-trigger-v0.369.md](repeated-damage-trigger-v0.369.md)
- v0.370（2026-12-23。0.370.0）: ログの監査（`tests/log_audit.py`）の規則 10 種類を直した。0.369.0 の全デッキの対戦（2,144 局）の監査の指摘 12 件は、どれも監査の側の抜けだった。エンジンの動作は変えていない。残った停止の決定用の一覧（K1〜K15）を加えた。文書: [audit-rules-v0.370.md](audit-rules-v0.370.md)
- v0.371（2026-12-23。0.371.0）: 手札からベンチに出したポケモンへの［ヒートプレート］・ロケット団の爆発ジムのダメージ（`movement.power_damage`・`movement.minefield_damage`）で、使える［ベンチガード］があれば使うかを聞く。今までは `UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK` で止めていた。ほかの、ワザでないダメージは未対応のまま。文書: [bench-guard-entry-v0.371.md](bench-guard-entry-v0.371.md)
- v0.372（2026-12-23。0.372.0）: ［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュ・ついているカードをもどす効果・自分のカウンターをとりのぞいたあとのマヒを決めるコインを、説明どおり投げる（`programs.evaded_effect_coin_stop`）。停止コード `UNRESOLVED_EVADED_EFFECT_COIN`（T19b）のプレイ用の続行規約 `PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR78@1`（CS-KYUURA-PLAY-TR77@1 の 83 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 をこの規約に入れかえた 83 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K1（T19b） の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr78-v0.372.md](play-convention-tr78-v0.372.md)
- v0.373（2026-12-23。0.373.0）: ダメージを受けないポケモンへの、［XXXXX］のコインと「ほのおのかぜ」のコインを、説明どおり投げる（`programs.prevented_coin_path_stop`）。停止コード `UNRESOLVED_PREVENTED_COIN_DAMAGE`（v0.4b）のプレイ用の続行規約 `PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR79@1`（CS-KYUURA-PLAY-TR78@1 の 83 規約のうち、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 をこの規約に入れかえた 83 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K1（v0.4b） の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr79-v0.373.md](play-convention-tr79-v0.373.md)
- v0.374（2026-12-23。0.374.0）: ［KEEP］でなくなるエネルギーカードのトラッシュだけを決めるワザのコイン（`programs.DiscardOpponentEnergy`）を、説明どおり投げる。停止コード `UNRESOLVED_KEEP_VOIDED_DISCARD_COIN`（KP2）のプレイ用の続行規約 `PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR80@1`（CS-KYUURA-PLAY-TR79@1 の 83 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr80-v0.374.md](play-convention-tr80-v0.374.md)
- v0.375（2026-12-23。0.375.0）: ［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるワザのコインを、説明どおり投げる（`programs.protected_discard_coin`）。停止コード `UNRESOLVED_DISCARD_PROTECTED_COIN`（AP1）のプレイ用の続行規約 `PC-DISCARD-PROTECTED-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR81@1`（CS-KYUURA-PLAY-TR80@1 の 84 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr81-v0.375.md](play-convention-tr81-v0.375.md)
- v0.376（2026-12-23。0.376.0）: 「ほかに必要な条件がたりないときには使えない」と書く写すワザで、ベンチに空きがないと失敗するワザを写せるようにした（`programs.copied_fails_lookup`）。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR82@1`（CS-KYUURA-PLAY-TR81@1 の 85 規約のうち、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 をこの規約に入れかえた 85 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K10 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr82-v0.376.md](play-convention-tr82-v0.376.md)
- v0.377（2026-12-23。0.377.0）: きぜつの例外を書いていない「バトル場をはなれられない」効果を受けたポケモンも、きぜつの処理をする（`persistent.leave_lock`・`procedures.knock_out`）。停止コード `UNRESOLVED_LEAVE_LOCK_KNOCKOUT`（AL1）のプレイ用の続行規約 `PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR83@1`（CS-KYUURA-PLAY-TR82@1 の 85 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr83-v0.377.md](play-convention-tr83-v0.377.md)
- v0.378（2026-12-23。0.378.0）: ［XXXXX］といっしょに使うワザで、ワザを使うときのコインを先に投げる（`flow._attack_body`）。停止コード `UNRESOLVED_GROUP_POWER_COIN_ORDER`（XP1）のプレイ用の続行規約 `PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR84@1`（CS-KYUURA-PLAY-TR83@1 の 86 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr84-v0.378.md](play-convention-tr84-v0.378.md)
- v0.379（2026-12-23。0.379.0）: 先攻の最初の番の「スケッチ」を、失敗として処理する（`programs.UseLastOpponentAttack`）。停止コード `UNRESOLVED_SKETCH_PRESENCE`（SK1）のプレイ用の続行規約 `PC-SKETCH-FAILS-ON-FIRST-TURN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR85@1`（CS-KYUURA-PLAY-TR84@1 の 87 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K9 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr85-v0.379.md](play-convention-tr85-v0.379.md)
- v0.380（2026-12-23。0.380.0）: 「やみのはどう」・「モクモク」を受けない相手のポケモンの特殊能力を、止めずに残す（`programs.FieldPowerSuppression`・`continuous.field_suppression_spares`）。停止コード `UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON`（DW2）のプレイ用の続行規約 `PC-FIELD-SUPPRESSION-SPARES-PROTECTED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR86@1`（CS-KYUURA-PLAY-TR85@1 の 88 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr86-v0.380.md](play-convention-tr86-v0.380.md)
- v0.381（2026-12-23。0.381.0）: 写した「たかくとぶ」・「つるぎのまい」・「きあいだめ」などの、次の自分の番のダメージを変える効果を、写したポケモンが持つ（`programs.SelfNextTurnAttackDamage`）。停止コード `UNSUPPORTED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-NEXT-TURN-EFFECTS-HELD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR87@1`（CS-KYUURA-PLAY-TR86@1 の 89 規約のうち、PC-COPIED-SELF-ATTACK-LOCK-HELD@1 をこの規約に入れかえた 89 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K15 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr87-v0.381.md](play-convention-tr87-v0.381.md)
- v0.382（2026-12-23。0.382.0）: はんげきのツメのダメージカウンターで、ワザを使ったポケモンもきぜつするとき、同時のきぜつとして処理する（`kernel.counters_to_damage_source_on_heads`）。停止コード `UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT`（C18）のプレイ用の続行規約 `PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR88@1`（CS-KYUURA-PLAY-TR87@1 の 89 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr88-v0.382.md](play-convention-tr88-v0.382.md)
- v0.383（2026-12-23。0.383.0）: ［こんじょう］を、同じワザの効果が当たる直前に使えるようにする（`programs.AttackRun.ko_prevention_conflict`・`programs.apply_ko_prevention`）。停止コード `UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT`（G37）のプレイ用の続行規約 `PC-GUTS-AT-HP-ZERO@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR89@1`（CS-KYUURA-PLAY-TR88@1 の 90 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr89-v0.383.md](play-convention-tr89-v0.383.md)
- v0.384（2026-12-23。0.384.0）: ほかのワザを使うワザを受けたあとの「オウムがえし」で、実際に処理したワザを出す（`programs.RepeatReceivedAttack`）。停止コード `UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK`（MM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-USES-PROCESSED-ATTACK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR90@1`（CS-KYUURA-PLAY-TR89@1 の 91 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K12 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr90-v0.384.md](play-convention-tr90-v0.384.md)
- v0.385（2026-12-23。0.385.0）: 「スケッチ」で写した「オウムがえし」を、使ったポケモンのワザとして説明どおり処理する（`programs.UseLastOpponentAttack`）。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR91@1`（CS-KYUURA-PLAY-TR90@1 の 92 規約のうち、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 をこの規約に入れかえた 92 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K11 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr91-v0.385.md](play-convention-tr91-v0.385.md)
- v0.386（2026-12-23。0.386.0）: おもてのカードがある山札の上に、カードをうらで置けるようにする（`faceup.note_place_top`・`zones`）。停止コード `UNRESOLVED_FACE_UP_DECK_PLACE_TOP`（FU4）のプレイ用の続行規約 `PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR92@1`（CS-KYUURA-PLAY-TR91@1 の 92 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K14 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr92-v0.386.md](play-convention-tr92-v0.386.md)
- v0.387（2026-12-23。0.387.0）: ［すごいへんしん］で［へんしん］を持つメタモンを選べるようにし、写した［へんしん］をはたらかせない（`effects.copied_form_problems`・`effects.copied_transforms`）。停止コード `UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER`（SV3）のプレイ用の続行規約 `PC-COPIED-TRANSFORM-NOT-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR93@1`（CS-KYUURA-PLAY-TR92@1 の 93 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の K13 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr93-v0.387.md](play-convention-tr93-v0.387.md)
- v0.388（2026-12-23。0.388.0）: ログの監査（`tests/log_audit.py`）の規則 7 種類を直した。0.387.0 の全デッキの対戦（2,144 局）の監査の指摘 11 局は、どれも監査の側の抜けだった。エンジンの動作は変えていない。文書: [audit-rules-v0.388.md](audit-rules-v0.388.md)
- v0.389（2026-12-23。0.389.0）: 0.387.0 の全デッキの対戦で残った 7 つの停止（T19b・TE1・SC1・HC9・SV3・SV2・TP3）の決定用の一覧（L1〜L7）を加えた。文書だけの版で、エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.389.md](play-stop-decision-sheet-v0.389.md)
- v0.390（2026-12-23。0.390.0）: ［とうめい］で受けないと決まった相手の対戦ポケモンへの効果だけを決めるコインを、共通の経路で投げる（`programs.evaded_opponent_coin`・`programs.void_coin_question`）。v0.372 の規約と入れかえた。停止コード `UNRESOLVED_EVADED_EFFECT_COIN`（T19b）のプレイ用の続行規約 `PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR94@1`（CS-KYUURA-PLAY-TR93@1 の 94 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 をこの規約に入れかえた 94 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr94-v0.390.md](play-convention-tr94-v0.390.md)
- v0.391（2026-12-23。0.391.0）: 「ゆびをふる」（ピクシー）を宣言する前に、相手のどのワザも条件がたりないかを確かめ、使えないとする（`programs.copy_usage_problem`）。v0.385 の規約と入れかえた。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR95@1`（CS-KYUURA-PLAY-TR94@1 の 94 規約のうち、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 をこの規約に入れかえた 94 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr95-v0.391.md](play-convention-tr95-v0.391.md)
- v0.392（2026-12-23。0.392.0）: ダメージの違う特殊な「どく」を受けたら置きかえる（`programs.poison_overwrite_lookup`・`conditions.poison` の `overwrite`）。停止コード `UNRESOLVED_SPECIAL_POISON_OVERWRITE`（TP3）のプレイ用の続行規約 `PC-NEW-POISON-REPLACES@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR96@1`（CS-KYUURA-PLAY-TR95@1 の 94 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr96-v0.392.md](play-convention-tr96-v0.392.md)
- v0.393（2026-12-23。0.393.0）: ［へんしん］のメタモンのエネルギーカードを、色ごとのトラッシュ（`programs.DiscardEachType`）と、のぞむならのトラッシュ（`programs.OptionalDiscardForBonus`）でもどの色としても選べるようにした。v0.330 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR97@1`（CS-KYUURA-PLAY-TR96@1 の 95 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 をこの規約に入れかえた 95 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr97-v0.393.md](play-convention-tr97-v0.393.md)
- v0.394（2026-12-23。0.394.0）: 1 つのワザで 2 匹以上の［ずらかる］が同時にはたらくとき、すべてもどしてから持ち主ごとに山札を 1 回切る（`kernel.settle_scram`）。v0.326 の規約と入れかえた。停止コード `UNRESOLVED_SCRAM_TIMING#command`（SC1）のプレイ用の続行規約 `PC-SCRAM-TOGETHER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR98@1`（CS-KYUURA-PLAY-TR97@1 の 95 規約のうち、PC-SCRAM-AT-REMAINING-HP@1 をこの規約に入れかえた 95 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr98-v0.394.md](play-convention-tr98-v0.394.md)
- v0.395（2026-12-23。0.395.0）: ［すごいへんしん］で、変身していない同じメタモンを選べるようにし、写した［すごいへんしん］は持たせない（`effects.copied_form_problems`・`effects.powers_of`）。v0.387 の規約と入れかえた。停止コード `UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER`（SV3）のプレイ用の続行規約 `PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR99@1`（CS-KYUURA-PLAY-TR98@1 の 95 規約のうち、PC-COPIED-TRANSFORM-NOT-USABLE@1 をこの規約に入れかえた 95 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr99-v0.395.md](play-convention-tr99-v0.395.md)
- v0.396（2026-12-23。0.396.0）: ［すごいへんしん］の変身のもとが進化したら、処理の終わりに、同じカードとしてあつかうカードを新しいカードに変える（`effects.settle_super_transforms`）。停止コード `UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE`（SV2）のプレイ用の続行規約 `PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR100@1`（CS-KYUURA-PLAY-TR99@1 の 95 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の L6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr100-v0.396.md](play-convention-tr100-v0.396.md)
- v0.397（2026-12-23。0.397.0）: ログの監査（`tests/log_audit.py`）で、［すごいへんしん］で HP の低い姿になってその場できぜつした局の誤った指摘を直した。エンジンの動作は変えていない。文書: [audit-transform-knockout-v0.397.md](audit-transform-knockout-v0.397.md)
- v0.398（2026-12-23。0.398.0）: 変身したメタモンが、ウソッキー（PF3-001）の［ものまね］を写して持てるようにした（`UNSUPPORTED_TRANSFORM_COPIED_POWER` の一部の解消。写せない特殊能力の一覧から外した）。新しい裁定・続行規約はない。文書: [copied-mimic-v0.398.md](copied-mimic-v0.398.md)
- v0.399（2026-12-23。0.399.0）: 状態の検査（`check_invariants`）が、相手の番に相手のワザの効果（「しんかのうた」）で 1 進化したことを数えず、次の持ち主の番の 2 進化を異常と判定していたのを直した。進化を受け付ける条件は変えていない。新しい裁定・続行規約はない。文書: [evolution-song-stage2-v0.399.md](evolution-song-stage2-v0.399.md)
- v0.400（2026-12-23。0.400.0）: 0.398.0 の全デッキの対戦（2,144 局）の監査で出た誤った指摘 5 種類（「どくをだす」と［ニュートラルシールド］・［とうめい］、［PERFORM］とこんらんのダメージ、「リフレクトシールド」が返すダメージ、2 匹以上の［まきびし］）を直した。テストの側だけの直しで、エンジンの動作は変えていない。文書: [audit-rules-v0.400.md](audit-rules-v0.400.md)
- v0.401（2026-12-23。0.401.0）: 0.398.0 の対戦（全デッキの 2,144 局と、メタモンのデッキの 52 局）で記録から決まらずに止まった 7 つの場面（M1〜M7）を、決定用の一覧にまとめた。どの項目もまだ承認を受けていない。文書だけの版で、エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.401.md](play-stop-decision-sheet-v0.401.md)
- v0.402（2026-12-23。0.402.0）: 「にげる」の入れ替えで変身の姿が変わって HP がのっているダメージ以下になったポケモンを、すぐあとに「きぜつ」させる（`engine._retreat_transform_knockouts`）。この場面の停止コードを `UNRESOLVED_MAX_HP_DROP` から TK1 に直した。v0.352 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR101@1`（CS-KYUURA-PLAY-TR100@1 の 96 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 をこの規約に入れかえた 96 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr101-v0.402.md](play-convention-tr101-v0.402.md)
- v0.403（2026-12-23。0.403.0）: ［へんしん］のメタモンの相手が［すごいへんしん］のメタモンでも止めず、その今の姿になる（`effects.live_form`・`effects.copied_form_problems`・`effects.powers_of`）。v0.365 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_COPIED_POWER`（TF1）のプレイ用の続行規約 `PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR102@1`（CS-KYUURA-PLAY-TR101@1 の 96 規約のうち、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 をこの規約に入れかえた 96 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr102-v0.403.md](play-convention-tr102-v0.403.md)
- v0.404（2026-12-23。0.404.0）: ［へんしん］のメタモンの相手が、「たねポケモン」としてあつかう進化カードでも止めず、その姿・種類になる（`effects.copied_form_problems`・`effects.field_stage`）。停止コード `UNRESOLVED_TRANSFORM_REVIVED_BASIC`（TF3）のプレイ用の続行規約 `PC-TRANSFORM-COPIES-BASIC-ENTRY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR103@1`（CS-KYUURA-PLAY-TR102@1 の 96 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr103-v0.404.md](play-convention-tr103-v0.404.md)
- v0.405（2026-12-23。0.405.0）: ワザの効果を受けない相手の対戦ポケモンにのせるマーカーだけを決める、ワザ全体のコインを説明どおり投げる（`programs.void_coin_question`）。v0.268 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_EFFECT_COIN`（HC3）のプレイ用の続行規約 `PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR104@1`（CS-KYUURA-PLAY-TR103@1 の 97 規約のうち、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 をこの規約に入れかえた 97 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr104-v0.405.md](play-convention-tr104-v0.405.md)
- v0.406（2026-12-23。0.406.0）: ［へんしん］のメタモンのエネルギーを、「○」エネルギーの数ぶんコインを投げるワザ（`programs.Coin` の `per_own_typed`・`programs.PlusHeadsPerAttachedType`・`programs.HeadsPerOwnTypedEnergy`）でもどの色としても数えるようにした。v0.393 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR105@1`（CS-KYUURA-PLAY-TR104@1 の 97 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 をこの規約に入れかえた 97 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr105-v0.406.md](play-convention-tr105-v0.406.md)
- v0.407（2026-12-23。0.407.0）: 手札から別のスタジアムを出してロケット団のアジトがなくなり、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる（`engine._play_stadium`・`flow.settle_after_stadium`）。停止コード `UNRESOLVED_MAX_HP_DROP`（MH1）のプレイ用の続行規約 `PC-STADIUM-REPLACED-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR106@1`（CS-KYUURA-PLAY-TR105@1 の 97 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr106-v0.407.md](play-convention-tr106-v0.407.md)
- v0.408（2026-12-23。0.408.0）: ［へんしん］のメタモンのエネルギーカードを、相手の「ドライアップ」でもどの色としてもトラッシュさせる（`programs.DiscardChosenTypedEnergyUntilTails`）。v0.406 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR107@1`（CS-KYUURA-PLAY-TR106@1 の 98 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 をこの規約に入れかえた 98 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の M5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr107-v0.408.md](play-convention-tr107-v0.408.md)
- v0.409（2026-12-23。0.409.0）: 変身したメタモンが、プテラ（neo3-042）の［げんしのきおく］を写して持てるようにした（`UNSUPPORTED_TRANSFORM_COPIED_POWER` の一部の解消。写せない特殊能力の一覧から外した）。新しい裁定・続行規約はない。文書: [copied-prehistoric-v0.409.md](copied-prehistoric-v0.409.md)
- v0.410（2026-12-23。0.410.0）: 0.408.0 で 81 局をやり直して残った停止と、M6 の実装で見つけたあつかいの違い（N1〜N4）を、決定用の一覧にまとめた。どの項目もまだ承認を受けていない。文書だけの版で、エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.410.md](play-stop-decision-sheet-v0.410.md)
- v0.411（2026-12-23。0.411.0）: ワザの途中の［ときわたり］（TW1 の続行規約）で山札にもどったポケモンを、場をはなれた相手の対戦ポケモンとして覚えるようにした（`kernel.time_travel_timing`・`res.secret_lost`）。残りの処理の内部エラーと、決定を待つあいだの `STATE_INTEGRITY` がなくなった。新しい裁定・続行規約はない。文書: [time-travel-decision-v0.411.md](time-travel-decision-v0.411.md)
- v0.412（2026-12-23。0.412.0）: ポケモンマーチ（neo1-076）の文面は「「ベイビィポケモン」または「たねポケモン」」なので、ログの監査がベイビィポケモンも認めるようにした。テストの側だけの直しで、エンジンの動作は変えていない。文書: [audit-pokemon-march-v0.412.md](audit-pokemon-march-v0.412.md)
- v0.413（2026-12-23。0.413.0）: 「場に出てから、1回しか使えない」ワザを写せるようにし、写したポケモンも 1 回だけとした（`programs.copy_status`・`programs.note_copied_once`・`effects.copied_once_used`）。v0.381 の規約と入れかえた。停止コード `UNSUPPORTED_COPIED_ATTACK`（VA1）のプレイ用の続行規約 `PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR108@1`（CS-KYUURA-PLAY-TR107@1 の 98 規約のうち、PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 をこの規約に入れかえた 98 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の N1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr108-v0.413.md](play-convention-tr108-v0.413.md)
- v0.414（2026-12-23。0.414.0）: ［すごいへんしん］のメタモンのエネルギーカードを、［へんしん］の規約と同じ箇所で、どの色としても数える・選べるようにした（`programs.transform_any_color`）。停止コードの表示を SV5 に直した。停止コード `UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS`（SV5）のプレイ用の続行規約 `PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR109@1`（CS-KYUURA-PLAY-TR108@1 の 98 規約 + 1）に入れた。2026-12-23 の利用者の決定（決定用の一覧の N3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr109-v0.414.md](play-convention-tr109-v0.414.md)
- v0.415（2026-12-23。0.415.0）: ［すごいへんしん］のメタモンが、［ばける］を持つカードの姿になってもよいようにし、写した［ばける］は使えないとした（`effects.copied_form_problems`・`engine._use_pokemon_power`）。v0.395 の規約と入れかえた。停止コード `UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER`（SV3）のプレイ用の続行規約 `PC-COPIED-CHANGING-POWERS-NOT-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR110@1`（CS-KYUURA-PLAY-TR109@1 の 99 規約のうち、PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の N2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr110-v0.415.md](play-convention-tr110-v0.415.md)
- v0.416（2026-12-23。0.416.0）: ［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら「進化ポケモン」としてあつかわない（`effects.copies_basic_entry`）。v0.404 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVIVED_BASIC`（TF3）のプレイ用の続行規約 `PC-TRANSFORMS-COPY-BASIC-ENTRY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR111@1`（CS-KYUURA-PLAY-TR110@1 の 99 規約のうち、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-23 の利用者の決定（決定用の一覧の N4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr111-v0.416.md](play-convention-tr111-v0.416.md)
- v0.417（2026-12-23。0.417.0）: 0.410.0・CS-KYUURA-PLAY-TR107@1 の全デッキの対戦（2,144 局）で残った、裁定のない停止 6 つ（O1〜O6）を、決定用の一覧にまとめた。どの項目もまだ承認を受けていない。文書だけの版で、エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.417.md](play-stop-decision-sheet-v0.417.md)
- v0.418（2026-12-24。0.418.0）: 「きょだいか」の効果が消えて最大HP がのっているダメージ以下に下がる「にげる」・トレーナー・特殊能力の入れ替えを受け付け、処理の終わりにきぜつさせる（`effects.left_active_drops`・`effects.left_active_ids`・`engine._retreat_knockouts`）。v0.407 の規約と入れかえた。停止コード `UNRESOLVED_MAX_HP_DROP`（MH1）のプレイ用の続行規約 `PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR112@1`（CS-KYUURA-PLAY-TR111@1 の 99 規約のうち、PC-STADIUM-REPLACED-KNOCKOUT@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr112-v0.418.md](play-convention-tr112-v0.418.md)
- v0.419（2026-12-24。0.419.0）: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］を、はたらかせずに処理を続ける（`kernel.settle_scram`・`effects.leave_lock_scram_lookup`・`effects.scram_passed`）。停止コード `UNRESOLVED_LEAVE_LOCK_SCRAM`（AL3）のプレイ用の続行規約 `PC-SCRAM-NOT-WHILE-LEAVE-LOCKED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR113@1`（CS-KYUURA-PLAY-TR112@1 の 99 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr113-v0.419.md](play-convention-tr113-v0.419.md)
- v0.420（2026-12-24。0.420.0）: 変身しているメタモンの「デンキとばし」で、どの色の基本エネルギーカードも選べるようにした（`programs.MoveOneEnergyToBench`・`effects.TRANSFORM_MOVE_ONE_PATH`）。v0.408 と v0.414 の規約を、1 つの規約に入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1・SV5）のプレイ用の続行規約 `PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR114@1`（CS-KYUURA-PLAY-TR113@1 の 100 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1 と PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr114-v0.420.md](play-convention-tr114-v0.420.md)
- v0.421（2026-12-24。0.421.0）: オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果を 1 度だけ与える（`programs.received_element`・`programs.ReflectedOpponentLock`）。停止コードは、どの集合でも `UNSUPPORTED_MIRROR_MOVE_EFFECT` から OM1 に直した。v0.367 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR115@1`（CS-KYUURA-PLAY-TR114@1 の 99 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr115-v0.421.md](play-convention-tr115-v0.421.md)
- v0.422（2026-12-24。0.422.0）: 「チェンジダメージ」で相手が効果を受けないとき、どちらのダメージカウンターも変えずに処理を続ける（`programs.SwapCounters`・`programs.shift_protected_lookup`）。v0.338 の規約と入れかえた。停止コード `UNRESOLVED_COUNTER_TRANSFER_PROTECTED`（CX1）のプレイ用の続行規約 `PC-COUNTER-SWAP-NOT-DONE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR116@1`（CS-KYUURA-PLAY-TR115@1 の 99 規約のうち、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 をこの規約に入れかえた 99 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr116-v0.422.md](play-convention-tr116-v0.422.md)
- v0.423（2026-12-24。0.423.0）: ブラッキーの「だましうち」で、除く効果の範囲によって受けるダメージが変わるとき、だれの効果も計算せずに 30 ダメージを与える（`kernel.unstated_scope_problem`・`kernel.deal_damage`）。停止コード `UNRESOLVED_IGNORED_EFFECTS_SCOPE`（FA1）のプレイ用の続行規約 `PC-FEINT-ATTACK-NO-EFFECTS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR117@1`（CS-KYUURA-PLAY-TR116@1 の 99 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の O6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr117-v0.423.md](play-convention-tr117-v0.423.md)
- v0.424（2026-12-24。0.424.0）: わるいマルマインの「エナジーボム」の宣言の前の先読みで、同じ基本エネルギーカードの写しを入れかえただけのつけ方をまとめる（`programs.MoveOwnEnergyToBench.dry_choices`）。雷 4 枚・超 2 枚・控え 5 匹は 15,625 通りから 1,050 通りになり、`UNSUPPORTED_PREFLIGHT_LIMIT` で止まらない。上限の数（4,096）は変えていない。新しい裁定・続行規約はない。文書: [energy-bomb-preflight-v0.424.md](energy-bomb-preflight-v0.424.md)
- v0.425（2026-12-24。0.425.0）: ログの監査で、［すごいへんしん］のメタモンの「メガフレイム」、「スケッチ」で写した「きあいだめ」のあとのダメージ、「ばくれつしんか」で山札に進化カードがない場面の誤った指摘を直した。テストの側だけで、エンジンの動作は変えていない。文書: [audit-gaps-v0.425.md](audit-gaps-v0.425.md)
- v0.426（2026-12-24。0.426.0）: 0.424.0 の全デッキの対戦で残った停止 6 つと、前の版で残した 2 つの場面を、決定用の一覧 P1〜P8 にまとめた（文書だけ。どの項目も未決定）。文書: [play-stop-decision-sheet-v0.426.md](play-stop-decision-sheet-v0.426.md)
- v0.427（2026-12-24。0.427.0）: ベイビィポケモンのルールのコインを、手順 4・5 のコインより先に投げる（`flow._baby_rule_failed`）。停止コード `UNRESOLVED_BABY_RULE_COIN_ORDER`（BQ1）のプレイ用の続行規約 `PC-BABY-RULE-COIN-FIRST@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR118@1`（CS-KYUURA-PLAY-TR117@1 の 100 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr118-v0.427.md](play-convention-tr118-v0.427.md)
- v0.428（2026-12-24。0.428.0）: ［へんしん］のメタモンが［いあつ］を持つカードの姿になってもよいようにし、写した［いあつ］をはたらかせる（`effects.copied_scare_lookup`・`continuous.scaring_powers`）。v0.403 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_COPIED_POWER`（TF1）のプレイ用の続行規約 `PC-COPIED-POWERS-SCARE-WORKS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR119@1`（CS-KYUURA-PLAY-TR118@1 の 101 規約のうち、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 をこの規約に入れかえた 101 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr119-v0.428.md](play-convention-tr119-v0.428.md)
- v0.429（2026-12-24。0.429.0）: 相手のポケモンについているレインボーエネルギーを、「ドライアップ」「サイコクラッシュ」で「○」エネルギーカードとして数え、選べるようにした（`programs.rainbow_as_typed` の経路 `opponent_attached_cards`）。v0.357 の規約と入れかえた。停止コード `UNRESOLVED_RAINBOW_ENERGY_TYPE`（RB1）のプレイ用の続行規約 `PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR120@1`（CS-KYUURA-PLAY-TR119@1 の 101 規約のうち、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 をこの規約に入れかえた 101 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr120-v0.429.md](play-convention-tr120-v0.429.md)
- v0.430（2026-12-24。0.430.0）: 「バトル場は穴だらけ!」のダメージに、受けるダメージを減らす効果を当てはめる（`effects.trainer_damage_reduced`）。停止コード `UNRESOLVED_TRAINER_DAMAGE_REDUCTION`（TD1）のプレイ用の続行規約 `PC-TRAINER-DAMAGE-REDUCED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR121@1`（CS-KYUURA-PLAY-TR120@1 の 101 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr121-v0.430.md](play-convention-tr121-v0.430.md)
- v0.431（2026-12-24。0.431.0）: ワザの途中の決定の前に、ワザと特殊能力のダメージで両方の残りHPがなくなっていても、続けられるようにした（`kernel.mid_attack_simultaneous`）。v0.382 の規約と入れかえた。停止コード `UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT`（C18）のプレイ用の続行規約 `PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR122@1`（CS-KYUURA-PLAY-TR121@1 の 102 規約のうち、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 をこの規約に入れかえた 102 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr122-v0.431.md](play-convention-tr122-v0.431.md)
- v0.432（2026-12-24。0.432.0）: 「ロックオン」を、ワザの効果を受けない相手にも使え、自分への効果を与えるようにした（`programs.SelfFailureWaiver`）。停止コード `UNRESOLVED_LOCK_ON_PROTECTED_TARGET`（LO1）のプレイ用の続行規約 `PC-LOCK-ON-PROTECTED-TARGET@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR123@1`（CS-KYUURA-PLAY-TR122@1 の 102 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr123-v0.432.md](play-convention-tr123-v0.432.md)
- v0.433（2026-12-24。0.433.0）: オニスズメの「オウムがえし」で、受けた「くいつく」の効果を 1 度だけ与える（`programs.reflected_path`・`programs.ReflectedOpponentLock`）。v0.421 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR124@1`（CS-KYUURA-PLAY-TR123@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr124-v0.433.md](play-convention-tr124-v0.433.md)
- v0.434（2026-12-24。0.434.0）: ［いなびかり］・［つるでひっぱる］で「きょだいか」の効果が消えて最大HP がのっているダメージ以下に下がる入れ替えを受け付け、反応の終わりにきぜつさせる（`effects.reaction_switch_knockout`・`reactions.attach_steps`・`engine._retreat_max_hp_drop_check`）。v0.418 の規約と入れかえた。停止コード `UNRESOLVED_MAX_HP_DROP`（MH1）のプレイ用の続行規約 `PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR125@1`（CS-KYUURA-PLAY-TR124@1 の 103 規約のうち、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の P8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr125-v0.434.md](play-convention-tr125-v0.434.md)
- v0.435（2026-12-24。0.435.0）: ライコウの［いなびかり］の入れ替えのあとに、入れ替えへの反応（マグカルゴの［やけのこり］）を処理するようにした（`reactions.answer`）。今までは処理されず、`pending_moves` に残り、対戦を保存できなかった。裁定・続行規約の変更はない。文書: [burst-magma-pool-v0.435.md](burst-magma-pool-v0.435.md)
- v0.436（2026-12-24。0.436.0）: ログの監査で、失敗した「しょくしゅをつかう」、「かわす」のあとの「ハリケーン」、写した「たおれこむ」の規約の記録、「もえあがる」でつけたエネルギーの「エナジーショック」の誤った指摘を直した。テストの側だけで、エンジンの動作は変えていない。文書: [audit-gaps-v0.436.md](audit-gaps-v0.436.md)
- v0.437（2026-12-24。0.437.0）: 0.435.0 の全デッキの対戦で残った停止を、決定用の一覧（Q1〜Q8）にまとめた。文書だけで、エンジンの動作は変えていない。どの項目も未決定。文書: [play-stop-decision-sheet-v0.437.md](play-stop-decision-sheet-v0.437.md)
- v0.438（2026-12-24。0.438.0）: ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体のコイン 1 枚を説明どおり投げる（`programs.void_coin_question`）。v0.405 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_EFFECT_COIN`（HC3）のプレイ用の続行規約 `PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR126@1`（CS-KYUURA-PLAY-TR125@1 の 103 規約のうち、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr126-v0.438.md](play-convention-tr126-v0.438.md)
- v0.439（2026-12-24。0.439.0）: 「フラッシュサーチ」で、山札が 3 枚より少なければ、あるだけ見て 1 枚を手札に加える（`programs.LookTopTakeOne`）。v0.361 の規約と入れかえた。停止コード `UNRESOLVED_ATTACK_DECK_TOP_SHORT`（LT1）のプレイ用の続行規約 `PC-FLASH-SEARCH-DECK-SHORT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR127@1`（CS-KYUURA-PLAY-TR126@1 の 103 規約のうち、PC-ATTACK-DECK-TOP-SHORT@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr127-v0.439.md](play-convention-tr127-v0.439.md)
- v0.440（2026-12-24。0.440.0）: 「オウムがえし」で、受けた「なきごえ」の効果も与える（`programs.ReflectedOpponentLock`）。v0.433 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR128@1`（CS-KYUURA-PLAY-TR127@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr128-v0.440.md](play-convention-tr128-v0.440.md)
- v0.441（2026-12-24。0.441.0）: 「きあいいっぱつ」を写せるようにし、「うら」の「どつく」を使えない効果も、写したポケモンが持つ（`programs.SelfAttackLock`・`programs.copy_status`）。v0.413 の規約と入れかえた。停止コード `UNSUPPORTED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR129@1`（CS-KYUURA-PLAY-TR128@1 の 103 規約のうち、PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 をこの規約に入れかえた 103 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr129-v0.441.md](play-convention-tr129-v0.441.md)
- v0.442（2026-12-24。0.442.0）: 「ぱっときえる」を使ったポケモンについているトレーナーカードを、手札にもどすすぐ前にトラッシュする（`programs.ReturnAttackerToHand`）。停止コード `UNRESOLVED_VANISH_OTHER_ATTACHED`（VH1）のプレイ用の続行規約 `PC-VANISH-OTHER-ATTACHED-DISCARDED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR130@1`（CS-KYUURA-PLAY-TR129@1 の 103 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr130-v0.442.md](play-convention-tr130-v0.442.md)
- v0.443（2026-12-24。0.443.0）: クチバシティジムのコインを、ワザを失敗させるコインのあとに投げる（`flow._stadium_coin_order`）。停止コード `UNRESOLVED_VERMILION_GYM_ATTACK_ORDER`（VM1）のプレイ用の続行規約 `PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR131@1`（CS-KYUURA-PLAY-TR130@1 の 104 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr131-v0.443.md](play-convention-tr131-v0.443.md)
- v0.444（2026-12-24。0.444.0）: 「オウムがえし」で、受けた回復と同じ数を相手からとりのぞく（`programs.ReflectedHeal`）。停止コード `UNSUPPORTED_MIRROR_MOVE_EFFECT`（UQ-COPIED-ATTACK）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-HEAL@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR132@1`（CS-KYUURA-PLAY-TR131@1 の 105 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr132-v0.444.md](play-convention-tr132-v0.444.md)
- v0.445（2026-12-24。0.445.0）: 「オウムがえし」で、受けた「選んだワザを使えない」効果を、ワザを選び直して与える（`programs.ReflectedAttackLock`）。v0.440 の規約と入れかえた。停止コード `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT`（OM1）のプレイ用の続行規約 `PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR133@1`（CS-KYUURA-PLAY-TR132@1 の 106 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 をこの規約に入れかえた 106 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の Q1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr133-v0.445.md](play-convention-tr133-v0.445.md)
- v0.446（2026-12-24。0.446.0）: わるいバクフーンの「ファイヤーラッシュ」の宣言の前の先読みで、特殊能力のない控えについている同じ基本エネルギーカードを、枚数だけにまとめる（`programs.DiscardFieldEnergyAnyNumber.dry_choices`）。対戦で止まった 5 つの場面は 594〜1,028 通りになり、`UNSUPPORTED_PREFLIGHT_LIMIT` で止まらない。上限の数（4,096）は変えていない。新しい裁定・続行規約はない。文書: [fire-rush-preflight-v0.446.md](fire-rush-preflight-v0.446.md)
- v0.447（2026-12-24。0.447.0）: 要素のあいだの決定をまたいで、入れ替えて出てきたポケモンの番号（`switched_results`）と、並びの最初の確かめの結果（`checked_results`）を運ぶ（`programs.AttackRun.suspend`・`restore`）。v0.446 までは、「ポイズンパワー」が［ぶんれつ］などの決定のあとに内部エラーになり、「ベトベトハンド」「からめとる」が［やけのこり］の決定のあとにどく・マヒを省いていた。新しい裁定・続行規約はない。文書: [decision-carried-results-v0.447.md](decision-carried-results-v0.447.md)
- v0.448（2026-12-24。0.448.0）: 観測が書き出しと同じ形で渡す記録（`turn_history`・`history`・`poison_mists`・`replacement_poisons`・`basic_entry`・`super_transform`）のカードの uid を、見る人に見える場所にあるときだけ書く（`observation._seen_record`）。監査は `cards`・`source_card`・`attacker_card` も見る（`log_audit._record_uids`）。対戦の処理は変わらない。新しい裁定・続行規約はない。文書: [observation-hidden-uids-v0.448.md](observation-hidden-uids-v0.448.md)
- v0.449（2026-12-24。0.449.0）: ログの監査で、「変わり身の術」の入れ替え（`ninja_trick`）のあとは、入れ替えたあとの相手の対戦ポケモンと控えで確かめる（`v449_switched`）。受けるときのコインでダメージを受けなかった記録も、「メラメラ」などのトラッシュの順番の確かめで数える。0.446.0 の全デッキの対戦の 2,144 局をやり直して、指摘は 0 件。エンジンの動作は変えていない。文書: [audit-ninja-trick-v0.449.md](audit-ninja-trick-v0.449.md)
- v0.450（2026-12-24。0.450.0）: 0.446.0 の全デッキの対戦で残った裁定の停止 4 つ（NB1・HC3・HC9・TK1。24 件・7 局）を、続行規約の決定用の一覧にまとめた。どの項目もまだ決まっていない。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.450.md](play-stop-decision-sheet-v0.450.md)
- v0.451（2026-12-24。0.451.0）: ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体の 2 枚以上のコインを説明どおり投げる（`programs.void_coin_question`）。v0.438 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_EFFECT_COIN`（HC3）のプレイ用の続行規約 `PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR134@1`（CS-KYUURA-PLAY-TR133@1 の 106 規約のうち、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 をこの規約に入れかえた 106 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の R2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr134-v0.451.md](play-convention-tr134-v0.451.md)
- v0.452（2026-12-24。0.452.0）: ネオのカードの「相手が「たねポケモン」なら」に、場のベイビィポケモンを当てない（`programs.OpponentAttackLock`）。停止コード `UNRESOLVED_NEO_TEXT_BASIC_BABY`（NB1）のプレイ用の続行規約 `PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR135@1`（CS-KYUURA-PLAY-TR134@1 の 106 規約 + 1）に入れた。2026-12-24 の利用者の決定（決定用の一覧の R1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr135-v0.452.md](play-convention-tr135-v0.452.md)
- v0.453（2026-12-24。0.453.0）: ワザで HP がのっているダメージ以下になった変身のポケモンを、ワザの終わりに姿がもどって以下でなくなっても「きぜつ」させる（`effects.release_frozen_forms`・`flow._finish_attack`）。v0.402 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR136@1`（CS-KYUURA-PLAY-TR135@1 の 107 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 をこの規約に入れかえた 107 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の R4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr136-v0.453.md](play-convention-tr136-v0.453.md)
- v0.454（2026-12-24。0.454.0）: 「ちょうのうりょく」で相手の「ちょうのうりょく」を選べるようにし、もう一度コインから処理する（`programs.CopyOpponentAttack.repeat_lookup`）。先読みは、同じワザを同じ場から始めるところで打ち切る。v0.391 の規約と入れかえた。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-ATTACK-REPEATS-COPYING@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR137@1`（CS-KYUURA-PLAY-TR136@1 の 107 規約のうち、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 をこの規約に入れかえた 107 規約）に入れた。2026-12-24 の利用者の決定（決定用の一覧の R3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr137-v0.454.md](play-convention-tr137-v0.454.md)
- v0.455（2026-12-24。0.455.0）: わるいリングマの「だいらんとう」の宣言の前の先読みで、同じ条件の控え（カード・進化の重なり・ダメージが同じで、特殊能力などのないもの）のコインを、「うら」→「おもて」の順の並びだけ試す（`programs.same_condition_bench`・`preflight.Oracle.coin_classes`）。対戦で止まった 10 の場面は 1,153〜3,073 通りになり、`UNSUPPORTED_PREFLIGHT_LIMIT` で止まらない。上限の数（4,096）は変えていない。新しい裁定・続行規約はない。文書: [battle-frenzy-preflight-v0.455.md](battle-frenzy-preflight-v0.455.md)
- v0.456（2026-12-25。0.456.0）: ［こんじょう］を使うかの決定を待つ状態の検査（`engine._ko_prevention_awaiting`・`_ko_prevention_decision_problems`・`check_invariants`）が、控えのサカキのカイリキー・同じワザで同時にきぜつするほかのポケモン・ワザの処理でバトル場をはなれたポケモンや進化したポケモンを認めず、正しいワザを `STATE_INTEGRITY` で断っていた不具合を直した。候補ときぜつの処理は変えていない。新しい裁定・続行規約はない（G8・G38 のとおり）。文書: [guts-knockout-check-v0.456.md](guts-knockout-check-v0.456.md)
- v0.457（2026-12-25。0.457.0）: ［シェルアーマー］を使うかの決定の検査（`engine._damage_option_decision_problems`）が、順に与えるダメージの並びの最初を控えに限り、相手の対戦ポケモンが受ける「だいらんとう」「ロックブラスト」「みだれうち」を `STATE_INTEGRITY` で断っていた不具合と、「ひばしら」「かえんだん」の控えへのダメージで答えのあとに内部エラーになる不具合（`programs.OptionalDiscardBenchDamage.decides`）を直した。新しい裁定・続行規約はない（v0.119 の 3.1 節のとおり）。文書: [shell-armor-check-v0.457.md](shell-armor-check-v0.457.md)
- v0.458（2026-12-25。0.458.0）: 同じ操作の中で残りHPが「10」になり、そのあと力がもどった［ずらかる］に、SC2 の続行規約 `PC-SCRAM-NOT-ON-POWER-RETURN@1`（なければ `UNRESOLVED_SCRAM_POWER_RESTORED`）を当てる（`kernel.settle_scram`・`record_scram_back`）。今までは内部エラーになるか、はたらいていた。規約・集合の内容は変えていない。新しい裁定・続行規約はない。文書: [scram-power-return-v0.458.md](scram-power-return-v0.458.md)
- v0.459（2026-12-25。0.459.0）: ログの監査（`tests/log_audit.py`）が、ダメージを受けない相手への「ダークフレイム」「いしなだれ」と、「よみがえらせる」などで出したベイビィポケモンを誤って指摘していたのを直した。エンジンの動作は変えていない。0.458.0 の全デッキの対戦 2,144 局は、直した監査で指摘 0 件。文書: [audit-gaps-v0.459.md](audit-gaps-v0.459.md)
- v0.460（2026-12-25。0.460.0）: 0.458.0 の全デッキの対戦で残った停止を、決定用の一覧（S1・S2）にまとめた。文書だけで、エンジンの動作は変えていない。どの項目も未決定。文書: [play-stop-decision-sheet-v0.460.md](play-stop-decision-sheet-v0.460.md)
- v0.461（2026-12-25。0.461.0）: ワザの効果を受けない相手の対戦ポケモンへの効果だけを決めるコインを、効果の種類によらず説明どおり投げる（`programs.void_coin_question`・`programs.DiscardOpponentEnergy`）。v0.451 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_EFFECT_COIN`（HC3）のプレイ用の続行規約 `PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR138@1`（CS-KYUURA-PLAY-TR137@1 の 107 規約のうち、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 をこの規約に入れかえた 107 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の S1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr138-v0.461.md](play-convention-tr138-v0.461.md)
- v0.462（2026-12-25。0.462.0）: ふうせんのみをつけた、こんらん状態のポケモンの「にげる」を受け付け、「うら」でもふうせんのみをトラッシュする（`engine._retreat`）。停止コード `UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT`（BB1）のプレイ用の続行規約 `PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR139@1`（CS-KYUURA-PLAY-TR138@1 の 107 規約 + 1）に入れた。2026-12-25 の利用者の決定（決定用の一覧の S2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr139-v0.462.md](play-convention-tr139-v0.462.md)
- v0.463（2026-12-25。0.463.0）: 「しんぴのこな」（ベイリーフ PF1-002）で特殊状態を防いだ記録を書くときの内部エラーを直した（`conditions._prevented`。v0.85 からの不具合）。規約・集合の内容は変えていない。新しい裁定・続行規約はない。文書: [pollen-shield-crash-v0.463.md](pollen-shield-crash-v0.463.md)
- v0.464（2026-12-25。0.464.0）: ログの監査（`tests/log_audit.py`）が、でこぼこジムのベイビィポケモンとそこから進化したたねポケモン、［おくりもの］で加えた「ポケモンのどうぐ」、手順 4 のコインの前にある宣言の時点の記録を誤って指摘していたのを直した。エンジンの動作は変えていない。0.462.0 の全デッキの対戦 2,144 局は、直した監査で指摘 0 件。文書: [audit-gaps-v0.464.md](audit-gaps-v0.464.md)
- v0.465（2026-12-25。0.465.0）: 0.462.0 の全デッキの対戦で残った停止を、決定用の一覧（U1〜U3）にまとめた。文書だけで、エンジンの動作は変えていない。どの項目も未決定。文書: [play-stop-decision-sheet-v0.465.md](play-stop-decision-sheet-v0.465.md)
- v0.466（2026-12-25。0.466.0）: 受けるダメージを変える特殊能力を、ポケモンチェックの「どく」・悪エネルギー・レインボーエネルギー・爆発ジムのダメージに当てはめる（`effects.non_attack_received_damage`）。RB4・EX1・DE1 もふくむ。停止コード `UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER`（KA1・RB4・EX1・DE1）のプレイ用の続行規約 `PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR140@1`（CS-KYUURA-PLAY-TR139@1 の 108 規約 + 1）に入れた。2026-12-25 の利用者の決定（決定用の一覧の U1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr140-v0.466.md](play-convention-tr140-v0.466.md)
- v0.467（2026-12-25。0.467.0）: 1 匹に 1 枚ずつコインを投げるワザを、［とうめい］のポケモンがいるときも、コイン → ダメージの順で処理する（`programs.all_coins_before_damage`）。停止コード `UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER`（TS1）のプレイ用の続行規約 `PC-ALL-ATTACK-COINS-BEFORE-DAMAGE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR141@1`（CS-KYUURA-PLAY-TR140@1 の 109 規約 + 1）に入れた。2026-12-25 の利用者の決定（決定用の一覧の U2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr141-v0.467.md](play-convention-tr141-v0.467.md)
- v0.468（2026-12-25。0.468.0）: 相手の「サイコクラッシュ」「ろうでん」「コアストリーム」が、［へんしん］のメタモンについている基本エネルギーカードを、どの色としても数える（`programs.transform_any_color` の新しい 3 つの経路）。v0.420 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_ENERGY_COUNT`（TE1・SV5）のプレイ用の続行規約 `PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR142@1`（CS-KYUURA-PLAY-TR141@1 の 110 規約のうち、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 をこの規約に入れかえた 110 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の U3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr142-v0.468.md](play-convention-tr142-v0.468.md)
- v0.469（2026-12-25。0.469.0）: 0.468.0 の全デッキの対戦で出た、監査の誤った指摘を直した（`tests/log_audit.py`。「どくをだす」のダメージを与えるポケモン・2 回目の「フラッシュ」・コインで写すワザ自身のコイン）。エンジンの動作は変えていない。文書: [audit-gaps-v0.469.md](audit-gaps-v0.469.md)
- v0.470（2026-12-25。0.470.0）: 0.468.0 の全デッキの対戦で残った停止の、決定用の一覧（V1 HB1・V2 DF1 の残り・V3 MH1 の残り）を加えた。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.470.md](play-stop-decision-sheet-v0.470.md)
- v0.471（2026-12-25。0.471.0）: 受けるダメージをへらす同じ力（［DARK df］・［NORMAL df］・［METAL df］）が 2 匹以上ではたらきうるとき、1 つだけはたらくとして計算する（`effects.with_copies`・`kernel.self_excluding_applied`）。v0.272 の規約と入れかえた。停止コード `UNRESOLVED_SELF_EXCLUDING_POWER_COPIES`（DF1）のプレイ用の続行規約 `PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR143@1`（CS-KYUURA-PLAY-TR142@1 の 110 規約のうち、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 をこの規約に入れかえた 110 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の V2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr143-v0.471.md](play-convention-tr143-v0.471.md)
- v0.472（2026-12-25。0.472.0）: ［ガスのからだ］の大きくする数がトレーナー・「にげる」でへって最大HP がダメージ以下に下がったポケモンを、使い終わったすぐあとに「きぜつ」させる（`engine._trainer_step`・`_retreat_knockouts`・`effects.hp_power_drops`）。v0.434 の規約と入れかえた。停止コード `UNRESOLVED_MAX_HP_DROP`（MH1）のプレイ用の続行規約 `PC-HP-POWER-WEAKENED-KNOCKOUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR144@1`（CS-KYUURA-PLAY-TR143@1 の 110 規約のうち、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 をこの規約に入れかえた 110 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の V3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr144-v0.472.md](play-convention-tr144-v0.472.md)
- v0.473（2026-12-25。0.473.0）: 「ちょうはつ」「ぶきみなとおぼえ」で手札からベンチに出したポケモンに、爆発ジムのコインを 1 匹ごとに投げる（`programs.place_from_hand_in_attack`）。停止コード `UNRESOLVED_ATTACK_HAND_BENCH_REACTION`（HB1）のプレイ用の続行規約 `PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR145@1`（CS-KYUURA-PLAY-TR144@1 の 110 規約 + 1）に入れた。2026-12-25 の利用者の決定（決定用の一覧の V1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr145-v0.473.md](play-convention-tr145-v0.473.md)
- v0.474（2026-12-25。0.474.0）: 控えのポケモンへの［かんでん］のダメージで、［ベンチガード］の決定を出す（`movement.conductivity_damage`）。エンジンの未対応の直しで、どの規約集合でも同じ。レインボーエネルギー・悪エネルギー・［こっそりかみつく］は未対応のまま。文書: [conductivity-bench-guard-v0.474.md](conductivity-bench-guard-v0.474.md)
- v0.475（2026-12-25。0.475.0）: ブーバーの「ファイヤーバーン」が、炎エネルギーの多い場でも先読みの上限に当たらない（v0.446 の「ファイヤーラッシュ」と同じまとめ方。`OptionalDiscardForBonus.dry_choices`）。上限の数・プレイヤーの選び方は変えない。どの規約集合でも同じ。文書: [fire-burn-preflight-v0.475.md](fire-burn-preflight-v0.475.md)
- v0.476（2026-12-25。0.476.0）: 0.473.0 の全デッキの対戦で残った停止の、決定用の一覧（Y1 G40・G16 の残り・Y2 HC3 の残り・Y3 HC9 の残り）を加えた。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.476.md](play-stop-decision-sheet-v0.476.md)
- v0.477（2026-12-25。0.477.0）: ダメージも効果も受けない相手への、ダメージと効果・ワザの成否を決めるコインを、説明どおり投げる（`programs.void_coin_question` の経路 `whole_attack_protected_damage_and_effect_coin`）。v0.461 の規約と入れかえた。停止コード `UNRESOLVED_PREVENTED_EFFECT_COIN`（HC3）のプレイ用の続行規約 `PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR146@1`（CS-KYUURA-PLAY-TR145@1 の 111 規約のうち、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 をこの規約に入れかえた 111 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の Y2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr146-v0.477.md](play-convention-tr146-v0.477.md)
- v0.478（2026-12-25。0.478.0）: 1 つのワザで 2 匹以上のきあいのハチマキがはたらくとき、並びの順に 1 匹ずつコインを投げる（`flow.focus_bands_in_order`）。v0.337 の規約と入れかえた。停止コード `UNRESOLVED_KO_PREVENTION_ORDER`（G40・G16）のプレイ用の続行規約 `PC-FOCUS-BANDS-IN-BOARD-ORDER@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR147@1`（CS-KYUURA-PLAY-TR146@1 の 111 規約のうち、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 をこの規約に入れかえた 111 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の Y1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr147-v0.478.md](play-convention-tr147-v0.478.md)
- v0.479（2026-12-25。0.479.0）: ワザを選んで写すワザで、「ゆびをふる」「おおきくゆびをふる」「ちょうのうりょく」を選べる（`CopyOpponentAttack.nested_lookup`。続きの情報 `copied_copying`）。v0.454 の規約と入れかえた。停止コード `UNRESOLVED_COPIED_ATTACK`（HC9）のプレイ用の続行規約 `PC-COPIED-ATTACK-CHOOSES-COPYING@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR148@1`（CS-KYUURA-PLAY-TR147@1 の 111 規約のうち、PC-COPIED-ATTACK-REPEATS-COPYING@1 をこの規約に入れかえた 111 規約）に入れた。2026-12-25 の利用者の決定（決定用の一覧の Y3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr148-v0.479.md](play-convention-tr148-v0.479.md)
- v0.480（2026-12-26。0.480.0）: 自分がもどるワザ（「スターブーメラン」など）で、相手がきあいのハチマキ・［こんじょう］・「こらえる」で残ったとき、監査が誤って指摘するのを直した。テストの側だけ。エンジンの動作は変えていない。文書: [audit-gaps-v0.480.md](audit-gaps-v0.480.md)
- v0.481（2026-12-26。0.481.0）: 特殊能力（［わんぱくパンチ］・［かんでん］・［ファイナルビーム］）のダメージで「かげぶんしん」の効果が消えたとき、監査が誤って指摘するのを直した。テストの側だけ。エンジンの動作は変えていない。文書: [audit-gaps-v0.481.md](audit-gaps-v0.481.md)
- v0.482（2026-12-26。0.482.0）: 0.480.0 の全デッキの対戦で残った停止の、決定用の一覧（AA1 LB2）を加えた。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.482.md](play-stop-decision-sheet-v0.482.md)
- v0.483（2026-12-26。0.483.0）: まきちらせ!ベトベトガスを使った時に［でんせつのからだ］がはたらいているバトル場のポケモンを、止める範囲から除く（`effects.add_trainer_turn_effect`・`continuous.goop_gas_spared`）。控えで効果を受けたポケモンは、バトル場に出ても力が止まったまま。停止コード `UNRESOLVED_LEGEND_BODY_GOOP_GAS`（LB2）のプレイ用の続行規約 `PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR149@1`（CS-KYUURA-PLAY-TR148@1 の 111 規約 + 1）に入れた。2026-12-26 の利用者の決定（決定用の一覧の AA1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr149-v0.483.md](play-convention-tr149-v0.483.md)
- v0.484（2026-12-26。0.484.0）: 期限のある効果のトレーナーを、手札にもどして同じ番にもう一度使うと、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [reused-turn-effect-trainer-v0.484.md](reused-turn-effect-trainer-v0.484.md)
- v0.485（2026-12-26。0.485.0）: ［でんせつのからだ］のポケモンがバトル場にいると、「ポケモンぎゃくしめい」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [reverse-switch-legend-body-v0.485.md](reverse-switch-legend-body-v0.485.md)
- v0.486（2026-12-26。0.486.0）: 変身したメタモンが、写した特殊能力で選ぶ場面になると、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [copied-power-decision-v0.486.md](copied-power-decision-v0.486.md)
- v0.487（2026-12-26。0.487.0）: ［トランスポート］・「しんかのうた」の選ぶ場面で、監査が誤って指摘するのを直す。テストの側だけ。エンジンの動作は変えていない。文書: [audit-hidden-counts-v0.487.md](audit-hidden-counts-v0.487.md)
- v0.488（2026-12-26。0.488.0）: トラッシュにベイビィポケモンがいると、「ボロのつりざお」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [old-rod-baby-v0.488.md](old-rod-baby-v0.488.md)
- v0.489（2026-12-26。0.489.0）: 「ナツメのサイキックコントロール」で使った、相手の「カスミ」などが内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [borrowed-trainer-effects-v0.489.md](borrowed-trainer-effects-v0.489.md)
- v0.490（2026-12-26。0.490.0）: トラッシュにミラクルエネルギーがあると、ミュウツーの「エネルギーきゅうしゅう」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [energy-absorption-miracle-v0.490.md](energy-absorption-miracle-v0.490.md)
- v0.491（2026-12-26。0.491.0）: 「思い出させる」のカードが同じ番にトラッシュをはなれると、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [recall-after-moving-v0.491.md](recall-after-moving-v0.491.md)
- v0.492（2026-12-26。0.492.0）: ［サイコリンク］のナツメのフーディンと、うらのカードがいっしょにあると、例外になるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [psychic-link-face-down-v0.492.md](psychic-link-face-down-v0.492.md)
- v0.493（2026-12-26。0.493.0）: ［でんせつのからだ］のポケモンだけが対象のトレーナーを、内部エラーでなく未裁定として止める。エンジンの不具合の直しで、内部エラーだった操作が、未裁定として止まるようになった。文書: [legend-body-only-targets-v0.493.md](legend-body-only-targets-v0.493.md)
- v0.494（2026-12-26。0.494.0）: わるいリングマの「ちょうはつ」で、選ぶと止まるカードしかないと内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [taunt-stopped-choices-v0.494.md](taunt-stopped-choices-v0.494.md)
- v0.495（2026-12-26。0.495.0）: 「ポケモンぎゃくしめい」「ワープポイント」で、［やけのこり］のマグカルゴが控えにもどると内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [afterburn-between-switches-v0.495.md](afterburn-between-switches-v0.495.md)
- v0.496（2026-12-26。0.496.0）: 色を変えたモルフォンを「マチス」で控えにもどすと、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [color-change-surge-v0.496.md](color-change-surge-v0.496.md)
- v0.497（2026-12-26。0.497.0）: 「お上品攻撃」をつけた「スピードスター」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [reduced-swift-v0.497.md](reduced-swift-v0.497.md)
- v0.498（2026-12-26。0.498.0）: 同じクイズ・「ポケモン性格判定」を同じ番に 2 回使うと、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [repeated-quiz-v0.498.md](repeated-quiz-v0.498.md)
- v0.499（2026-12-26。0.499.0）: わるいクロバットの「ダークドレイン」の途中に決定が入ると、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [dark-drain-decisions-v0.499.md](dark-drain-decisions-v0.499.md)
- v0.500（2026-12-26。0.500.0）: ［ふしぎなガス］がはたらく場で、やさしいトゲチックなどを手札に持つと例外になるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [entry-power-strange-gas-v0.500.md](entry-power-strange-gas-v0.500.md)
- v0.501（2026-12-26。0.501.0）: わるいヘルガーの「ぶきみなとおぼえ」で、選べるカードがどれも止まるとき、内部エラーでなく未裁定として対戦を止める。エンジンの不具合の直しで、内部エラーだった操作が、未裁定として止まるようになった。文書: [eerie-howl-dead-end-v0.501.md](eerie-howl-dead-end-v0.501.md)
- v0.502（2026-12-26。0.502.0）: 「ポケモンぎゃくしめい」「ワープポイント」の途中で、［まきびし］によりきぜつすると内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [knockout-between-switches-v0.502.md](knockout-between-switches-v0.502.md)
- v0.503（2026-12-26。0.503.0）: うらのトレーナーカードがバトル場にいて、相手がマヒのワザを使うと内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [lost-face-down-paralysis-v0.503.md](lost-face-down-paralysis-v0.503.md)
- v0.504（2026-12-26。0.504.0）: 控えにうらのカードがいると、レディアンの「バトンタッチ」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [baton-pass-face-down-v0.504.md](baton-pass-face-down-v0.504.md)
- v0.505（2026-12-26。0.505.0）: 片方の山札におもてのカードがあると、ネイティオの「みらいよち」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [foresight-face-up-deck-v0.505.md](foresight-face-up-deck-v0.505.md)
- v0.506（2026-12-26。0.506.0）: ［エナジーバーン］で「炎」にしたマルマインを「ほのおのうず」でトラッシュすると、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [burned-electrode-v0.506.md](burned-electrode-v0.506.md)
- v0.507（2026-12-26。0.507.0）: 変身したメタモンの「ファイヤーラッシュ」「ロックブラスト」が内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [transformed-energy-discard-v0.507.md](transformed-energy-discard-v0.507.md)
- v0.508（2026-12-26。0.508.0）: 「まきこむ」でおもての山札をトラッシュして相手をきぜつさせると、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [milled-face-up-knockout-v0.508.md](milled-face-up-knockout-v0.508.md)
- v0.509（2026-12-26。0.509.0）: 色を変えたあとに「ばける」を解くと、内部エラーになるのを直す。エンジンの不具合の直しで、使えなかった正しい操作が使えるようになった。文書: [color-change-disguise-v0.509.md](color-change-disguise-v0.509.md)
- v0.510（2026-12-27。0.510.0）: 診断の表に、続行規約の拒否コード 2 つを足す。対戦の処理は同じ。文書: [diagnostic-convention-codes-v0.510.md](diagnostic-convention-codes-v0.510.md)
- v0.511（2026-12-27。0.511.0）: 全カードの無作為の調べで見つかった、ログの監査の誤った指摘を直す。エンジンの処理は同じ。文書: [audit-sweep-v0.511.md](audit-sweep-v0.511.md)
- v0.512（2026-12-27。0.512.0）: 切ったあとの山札から引いたカードを、おもてのカードとして公開していたのを直す。エンジンの不具合の直しで、余分な公開と、余分な停止がなくなった。文書: [face-up-deck-shuffled-first-v0.512.md](face-up-deck-shuffled-first-v0.512.md)
- v0.513（2026-12-27。0.513.0）: エネルギーをトラッシュしたあとのダメージで、お上品攻撃と［シェルアーマー］を使えるようにする。エンジンの未対応だった場面の処理。文書: [decision-after-discard-v0.513.md](decision-after-discard-v0.513.md)
- v0.514（2026-12-27。0.514.0）: 2 つの入れ替えの途中で［きせきのかぜ］が止んだとき、ミラクルエネルギーをトラッシュして続ける。エンジンの未対応だった場面の処理。文書: [miracle-energy-between-switches-v0.514.md](miracle-energy-between-switches-v0.514.md)
- v0.515（2026-12-27。0.515.0）: どの答えでも止まる場面のうち、裁定の問い 1 つの決定用の一覧（AB1）。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.515.md](play-stop-decision-sheet-v0.515.md)
- v0.516（2026-12-27。0.516.0）: ワザで与えた受けるダメージを変える効果を、特殊能力のダメージにも当てはめる（`effects.lasting_power_damage_changes`・`received_power_damage`）。「もろばバサミ」を「バトル場は穴だらけ!」のダメージにも当てはめる（`effects.trainer_damage_reduced`）。v0.430 の規約と入れかえた。停止コード `UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE`（DB1・IF1・GN1・TD1）のプレイ用の続行規約 `PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR150@1`（CS-KYUURA-PLAY-TR149@1 の 112 規約のうち、PC-TRAINER-DAMAGE-REDUCED@1 をこの規約に入れかえた 112 規約）に入れた。2026-12-27 の利用者の決定（決定用の一覧の AB1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr150-v0.516.md](play-convention-tr150-v0.516.md)
- v0.517（2026-12-27。0.517.0）: 退化したポケモンと、その姿を写していた相手のメタモンが、同時にきぜつする場面を直す。エンジンの不具合の直し。文書: [devolve-copied-form-knockout-v0.517.md](devolve-copied-form-knockout-v0.517.md)
- v0.518（2026-12-27。0.518.0）: ［すごいへんしん］をした番に、写した［エナジーしんか］を使えるようにする。エンジンの不具合の直し。文書: [copied-reaction-power-log-v0.518.md](copied-reaction-power-log-v0.518.md)
- v0.519（2026-12-27。0.519.0）: 「おいうち」のダメージの確かめを、「にげる」ためのエネルギーをトラッシュしたあとの場で計算する。エンジンの不具合の直し。文書: [pursuit-after-retreat-energy-v0.519.md](pursuit-after-retreat-energy-v0.519.md)
- v0.520（2026-12-27。0.520.0）: 同じメタモンを続けて選んだ［すごいへんしん］も、規約の記録を 1 回ごとに書く。記録の抜けの直しで、対戦の進み方は変わらない。文書: [super-transform-again-record-v0.520.md](super-transform-again-record-v0.520.md)
- v0.521（2026-12-27。0.521.0）: 新しい seed の無作為の調べで見つかった、ログの監査の見落としを直す。テスト用の監査だけ。エンジンの動作は変えていない。文書: [audit-sweep-v0.521.md](audit-sweep-v0.521.md)
- v0.522（2026-12-27。0.522.0）: ミラクルエネルギーをつけたミュウの「サイコデュープ」で、操作の候補を取り出せないのを直す。エンジンの不具合の直し。文書: [combined-copy-question-v0.522.md](combined-copy-question-v0.522.md)
- v0.523（2026-12-27。0.523.0）: 「でこぼこジム」とベイビィポケモンの姿のメタモンで、操作の候補を取り出せないのを直す。エンジンの不具合の直し。文書: [retreat-cost-stop-candidates-v0.523.md](retreat-cost-stop-candidates-v0.523.md)
- v0.524（2026-12-27。0.524.0）: コクーンの「どくをだす」が返す控えへのダメージで、［ベンチガード］を使えるようにする。エンジンの不具合の直し。文書: [secrete-poison-bench-guard-v0.524.md](secrete-poison-bench-guard-v0.524.md)
- v0.525（2026-12-27。0.525.0）: 「でんれい」で控えから出したポケモンが［まきびし］で HP を失っても、続けられるようにする。エンジンの不具合の直し。文書: [spikes-during-attack-decision-v0.525.md](spikes-during-attack-decision-v0.525.md)
- v0.526（2026-12-27。0.526.0）: 錯乱ジムで相手が借りたトレーナーで出したポケモンの、場に出たときの特殊能力を使えるようにする。エンジンの不具合の直し。文書: [chaos-gym-entry-power-v0.526.md](chaos-gym-entry-power-v0.526.md)
- v0.527（2026-12-27。0.527.0）: 「サカキ」で場に出した番に進化したポケモンを、次の自分の番に進化できるようにする。エンジンの不具合の直し。文書: [permitted-evolution-next-turn-v0.527.md](permitted-evolution-next-turn-v0.527.md)
- v0.528（2026-12-27。0.528.0）: 「しんかのうた」で、どのポケモンも選ぶと止まるときに、「選ばない」と答えられるようにする。エンジンの不具合の直し。文書: [evolution-song-declined-v0.528.md](evolution-song-declined-v0.528.md)
- v0.529（2026-12-27。0.529.0）: サイドを取る決定・バトル場に出す決定の前に、ミラクルエネルギーをトラッシュする。エンジンの未対応だった場面の処理。文書: [miracle-energy-after-knockout-v0.529.md](miracle-energy-after-knockout-v0.529.md)
- v0.530（2026-12-27。0.530.0）: ［エネエネ］でつけられるのが、たねポケモンでない自分のうらのカードだけなら、使う前に断る。使う前に断るようにした。文書: [face-down-dead-end-v0.530.md](face-down-dead-end-v0.530.md)
- v0.531（2026-12-27。0.531.0）: 「ポケモンぎゃくしめい」で、相手が選べる控えがうらのカードだけなら、使う前に断る。使う前に断るようにした。文書: [face-down-switch-dead-end-v0.531.md](face-down-switch-dead-end-v0.531.md)
- v0.532（2026-12-27。0.532.0）: 3 回目の seed の無作為の調べで見つかった、ログの監査の見落としを直す。テスト用の監査だけ。エンジンの動作は変えていない。文書: [audit-sweep-v0.532.md](audit-sweep-v0.532.md)
- v0.533（2026-12-28。0.533.0）: うらのカードがあると、悪エネルギーのあるポケモンチェックで番を終えられないのを直す。エンジンの不具合の直し。文書: [face-down-pokemon-check-v0.533.md](face-down-pokemon-check-v0.533.md)
- v0.534（2026-12-28。0.534.0）: ポケモンチェックの悪エネルギーのダメージに、［ベンチガード］を使うかを聞く。エンジンの未対応の直し。文書: [darkness-bench-guard-v0.534.md](darkness-bench-guard-v0.534.md)
- v0.535（2026-12-28。0.535.0）: ポケモンチェックの、ダメージときのみの順番を、番を終えたプレイヤーに聞く。エンジンの記録の訂正と直し。文書: [pokemon-check-order-v0.535.md](pokemon-check-order-v0.535.md)
- v0.536（2026-12-28。0.536.0）: ポケモンチェックの 1 の途中で HP 以上になったポケモンを、続行規約があれば止めずに、2 のあとに 1 回だけ判定する（`procedures._step_one_stop`・`pokemon_check_poison`）。停止コード `UNRESOLVED_POKEMON_CHECK_BERRY_ORDER`（BY1）のプレイ用の続行規約 `PC-CHECK-BERRY-AFTER-REACHING-HP@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR151@1`（CS-KYUURA-PLAY-TR150@1 の 112 規約 + 1）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AC1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr151-v0.536.md](play-convention-tr151-v0.536.md)
- v0.537（2026-12-28。0.537.0）: どの答えも受け付けられない決定で、対戦を止める（最大HPの低下・［ずらかる］）。エンジンの不具合の直し。文書: [promote-dead-end-halt-v0.537.md](promote-dead-end-halt-v0.537.md)
- v0.538（2026-12-28。0.538.0）: 両方のプレイヤーのくろこげマーカーのコインを、どちらの場から投げるかを聞く。エンジンの記録の訂正と直し。文書: [char-coin-order-v0.538.md](char-coin-order-v0.538.md)
- v0.539（2026-12-28。0.539.0）: 続けて「きぜつ」した記録の間に、ほかの記録が入ると、監査が誤って指摘するのを直す。テストの側だけの直し。文書: [audit-gaps-v0.539.md](audit-gaps-v0.539.md)
- v0.540（2026-12-28。0.540.0）: README の入口の古い版・開発用の集合の記述を直す。文書とテストだけ。エンジンの動作は変えていない。文書: [readme-current-version-v0.540.md](readme-current-version-v0.540.md)
- v0.541（2026-12-28。0.541.0）: 全カードの無作為の調べで対戦が止まる場面の、決定用の一覧（AD1〜AD8）。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.541.md](play-stop-decision-sheet-v0.541.md)
- v0.542（2026-12-28。0.542.0）: ポケモンチェックの両方のきぜつを、きのみのある場と、くろこげマーカーのダメージのある場面でも、続行規約があれば止めずに、2 のあとに同時のきぜつとして判定する（`procedures._pokemon_check_plan`）。停止コード `UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT`（ポケモンチェックの両方のきぜつ）のプレイ用の続行規約 `PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR152@1`（CS-KYUURA-PLAY-TR151@1 の 113 規約のうち、PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1 をこの規約に入れかえた 113 規約）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr152-v0.542.md](play-convention-tr152-v0.542.md)
- v0.543（2026-12-28。0.543.0）: きぜつなどのあとの交代で、相手が出したポケモンの姿になって HP がダメージ以下になった変身のポケモンを、すぐあとに「きぜつ」させる（`flow.transform_promoted_knockout`）。v0.453 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR153@1`（CS-KYUURA-PLAY-TR152@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 をこの規約に入れかえた 113 規約）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr153-v0.543.md](play-convention-tr153-v0.543.md)
- v0.544（2026-12-28。0.544.0）: ポケモンチェックの 3・4 で回復して変身の姿が変わり、HP がダメージ以下になったポケモンを、次の番の前に「きぜつ」させる（`procedures.pokemon_check_sleep_and_paralysis`・`flow._sleep_and_paralysis`。決定の続き `begin_turn`）。この場面の停止コードを MH1 から TK1 に直した。v0.543 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING`（TK1）のプレイ用の続行規約 `PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR154@1`（CS-KYUURA-PLAY-TR153@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 をこの規約に入れかえた 113 規約）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr154-v0.544.md](play-convention-tr154-v0.544.md)
- v0.545（2026-12-28。0.545.0）: ポケモンチェックの 1・2 の処理 1 つごとに、残りHPが「10」になった［ずらかる］をはたらかせる（`procedures._ScramSteps`・`pokemon_check_poison`）。［ずらかる］ときぜつで両方のバトル場が空くと番を終えられない不具合も直した（`engine._pokemon_check_emptied_both`。どの集合でも）。停止コード `UNRESOLVED_SCRAM_TIMING#pokemon-check`（SC1）のプレイ用の続行規約 `PC-SCRAM-DURING-POKEMON-CHECK@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR155@1`（CS-KYUURA-PLAY-TR154@1 の 113 規約 + 1）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr155-v0.545.md](play-convention-tr155-v0.545.md)
- v0.546（2026-12-28。0.546.0）: ［ポイズンミスト］を使ったポケモンが場にいるまま力が消えた記録を、続行規約があれば当てはめない（`effects.poison_check_amount`）。停止コード `UNRESOLVED_POISON_MIST_SOURCE#power-lost`（PO3）のプレイ用の続行規約 `PC-POISON-MIST-POWER-LOST@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR156@1`（CS-KYUURA-PLAY-TR155@1 の 114 規約 + 1）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr156-v0.546.md](play-convention-tr156-v0.546.md)
- v0.547（2026-12-28。0.547.0）: ［へんしん］のメタモンが［きせきのかぜ］を持つカードの姿になってもよいようにし、写した［きせきのかぜ］をはたらかせる（`effects.copied_wind_lookup`）。v0.428 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_COPIED_POWER`（TF1）のプレイ用の続行規約 `PC-COPIED-POWERS-WIND-WORKS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR157@1`（CS-KYUURA-PLAY-TR156@1 の 115 規約のうち、PC-COPIED-POWERS-SCARE-WORKS@1 をこの規約に入れかえた 115 規約）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr157-v0.547.md](play-convention-tr157-v0.547.md)
- v0.548（2026-12-28。0.548.0）: ポケモンチェックの始めに、悪エネルギーの効果を受けるうらのカードを、続行規約があればおもてにする（`procedures._reveal_darkness_holders`）。停止コード `UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY`（FD1）のプレイ用の続行規約 `PC-FACE-DOWN-DARKNESS-REVEALED@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR158@1`（CS-KYUURA-PLAY-TR157@1 の 115 規約 + 1）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr158-v0.548.md](play-convention-tr158-v0.548.md)
- v0.549（2026-12-28。0.549.0）: 「ぶきみなとおぼえ」で手札から出したポケモンの、場に出た時の特殊能力を、入れ替える前に持ち主が使えるようにした（`programs.OpponentHandToBenchThenSwitch`・`reactions.ATTACK`）。v0.473 の規約と入れかえた。停止コード `UNRESOLVED_ATTACK_HAND_BENCH_REACTION`（HB1）のプレイ用の続行規約 `PC-ATTACK-HAND-BENCH-REACTIONS@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR159@1`（CS-KYUURA-PLAY-TR158@1 の 116 規約のうち、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 をこの規約に入れかえた 116 規約）に入れた。2026-12-28 の利用者の決定（決定用の一覧の AD5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr159-v0.549.md](play-convention-tr159-v0.549.md)
- v0.550（2026-12-29。0.550.0）: 「マチス」で出したポケモンの特殊能力を使わないと答えられない場面を直す。エンジンの不具合の直し。文書: [entry-power-declined-trainer-end-v0.550.md](entry-power-declined-trainer-end-v0.550.md)
- v0.551（2026-12-29。0.551.0）: うらのカードにエネルギーをつけ、［かんでん］のダメージを受けるとき、おもてにする。エンジンの不具合の直し。文書: [conductivity-face-down-v0.551.md](conductivity-face-down-v0.551.md)
- v0.552（2026-12-29。0.552.0）: 両方がきぜつしたあと、出したうらのカードをトラッシュしたら、すぐに出し直す。エンジンの不具合の直し。文書: [face-down-replacement-discarded-v0.552.md](face-down-replacement-discarded-v0.552.md)
- v0.553（2026-12-29。0.553.0）: 写した［こんじょう］の答えで、内部エラーになるのを直す。エンジンの不具合の直し。文書: [copied-guts-v0.553.md](copied-guts-v0.553.md)
- v0.554（2026-12-29。0.554.0）: 監査が、うらのカードへの「ダメージシフト」を誤って指摘するのを直す。監査の誤りの直し。文書: [audit-shift-target-discarded-v0.554.md](audit-shift-target-discarded-v0.554.md)
- v0.555（2026-12-29。0.555.0）: 場に出たときの特殊能力を使うか聞く前に、ミラクルエネルギーをトラッシュする。エンジンの不具合の直し。文書: [miracle-energy-before-entry-power-v0.555.md](miracle-energy-before-entry-power-v0.555.md)
- v0.556（2026-12-29。0.556.0）: ［へんしん］のメタモンが「きぜつ」したとき、写した「ふしちょう」を使えるようにした（`effects.copied_rebirth_lookup`・`kernel.copied_rebirth_question`）。規約のない集合では、内部のエラー（STATE_INTEGRITY）だった場面を、理由のある停止にした。v0.547 の規約と入れかえた。停止コード `UNRESOLVED_TRANSFORM_COPIED_POWER`（TF1）のプレイ用の続行規約 `PC-COPIED-POWERS-REBIRTH-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR160@1`（CS-KYUURA-PLAY-TR159@1 の 116 規約のうち、PC-COPIED-POWERS-WIND-WORKS@1 をこの規約に入れかえた 116 規約）に入れた。2026-12-29 の利用者の決定（決定用の一覧の AD9 の案 A）で、公式の裁定ではない。ほかの集合では、理由のある停止（TF1・［すごいへんしん］は SV3）になる。文書: [play-convention-tr160-v0.556.md](play-convention-tr160-v0.556.md)
- v0.557（2026-12-29。0.557.0）: ［すごいへんしん］のメタモンが「きぜつ」したとき、写した「ふしちょう」を使えるようにした（`effects.copied_rebirth_of`・`kernel.copied_rebirth_question`）。v0.415 の規約と入れかえた。停止コード `UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER`（SV3）のプレイ用の続行規約 `PC-SUPER-COPIED-REBIRTH-USABLE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR161@1`（CS-KYUURA-PLAY-TR160@1 の 116 規約のうち、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 をこの規約に入れかえた 116 規約）に入れた。2026-12-29 の利用者の決定（決定用の一覧の AD10 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr161-v0.557.md](play-convention-tr161-v0.557.md)
- v0.558（2026-12-29。0.558.0）: ミラクルエネルギーをつけたメタモンが相手をきぜつさせると、内部エラーになるのを直す。エンジンの不具合の直し。文書: [miracle-energy-knockout-record-v0.558.md](miracle-energy-knockout-record-v0.558.md)
- v0.559（2026-12-29。0.559.0）: 片方だけがきぜつしたときも、トラッシュしたうらのカードの代わりを、すぐに出し直す。エンジンの不具合の直し。文書: [face-down-replacement-single-v0.559.md](face-down-replacement-single-v0.559.md)
- v0.560（2026-12-29。0.560.0）: うらのカードが控えにいるとき、「エナジーボム」が内部エラーになるのを直す。エンジンの不具合の直し。文書: [energy-bomb-face-down-v0.560.md](energy-bomb-face-down-v0.560.md)
- v0.561（2026-12-30。0.561.0）: 履歴の記録が要るかの答えを覚えて、うらのカードの確かめを速くする。処理の速さだけの変更で、対戦の結果は変わらない。文書: [history-needed-memo-v0.561.md](history-needed-memo-v0.561.md)
- v0.562（2026-12-30。0.562.0）: 無作為の対戦で操作だけが断られる場面の、決定用の一覧（AE1〜AE10）。文書だけ。エンジンの動作は変えていない。文書: [play-stop-decision-sheet-v0.562.md](play-stop-decision-sheet-v0.562.md)
- v0.563（2026-12-30。0.563.0）: おもての山札があっても、「にせオーキドの発明」でサイドを置きなおせるようにする。エンジンの不具合の直し。文書: [fake-oaks-invention-face-up-v0.563.md](fake-oaks-invention-face-up-v0.563.md)
- v0.564（2026-12-30。0.564.0）: エネルギー回収・超エネルギー回収の 0 枚の答えを、手札からの通常の使用のほかの経路でも、続行規約があれば受け付ける（`effects.DiscardFromHandThenRetrieveEnergy`）。停止コード `UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE`（ER9・SR2）のプレイ用の続行規約 `PC-UP-TO-ZERO-CHOICE-ANY-USE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR162@1`（CS-KYUURA-PLAY-TR161@1 の 116 規約のうち、PC-ENERGY-RETRIEVAL-ZERO@1 と PC-UP-TO-ZERO-CHOICE@1 をこの規約に入れかえた 115 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE3 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr162-v0.564.md](play-convention-tr162-v0.564.md)
- v0.565（2026-12-30。0.565.0）: ［でんせつのからだ］のポケモンに関わるトレーナーのうち、効果の登録に経路の印（`legend_body_path`）のあるものを、続行規約があれば、そのポケモンへの効果だけを行わずに使い終える。停止コード `UNRESOLVED_LEGEND_BODY_TRAINER_TARGET`（LB1）のプレイ用の続行規約 `PC-LEGEND-BODY-TRAINER-TARGET-ALL@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR163@1`（CS-KYUURA-PLAY-TR162@1 の 115 規約のうち、PC-LEGEND-BODY-TRAINER-TARGET@1 をこの規約に入れかえた 115 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE1 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr163-v0.565.md](play-convention-tr163-v0.565.md)
- v0.566（2026-12-30。0.566.0）: おもてのカードがある山札の上を見てもどす・並べ替える処理を、続行規約があれば、カードごとの向きを変えずに続ける（`faceup.note_look`・`faceup.command_problem`）。停止コード `UNRESOLVED_FACE_UP_DECK_LOOK_RETURN`（FU5）のプレイ用の続行規約 `PC-FACE-UP-DECK-LOOK-KEEPS-FACING@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR164@1`（CS-KYUURA-PLAY-TR163@1 の 115 規約 + 1）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE2 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr164-v0.566.md](play-convention-tr164-v0.566.md)
- v0.567（2026-12-30。0.567.0）: 「たたきつけろ!挑戦状」で選んだ、おもてになっていた山札のカードを、続行規約があれば、うらにして置く（`faceup.command_problem`・`faceup.settle`）。停止コード `UNRESOLVED_FACE_UP_DECK_MOVE`（FU6）のプレイ用の続行規約 `PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR165@1`（CS-KYUURA-PLAY-TR164@1 の 116 規約 + 1）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE8 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr165-v0.567.md](play-convention-tr165-v0.567.md)
- v0.568（2026-12-30。0.568.0）: 自分の控えについているレインボーエネルギーを選ぶワザと、特殊能力のつけかえ・［ガスのからだ］で、続行規約があれば「○」エネルギーカードとして数え、選べるようにした（`resolution.programs.rainbow_as_typed`・`effects.rainbow_typed_lookup`）。停止コード `UNRESOLVED_RAINBOW_ENERGY_TYPE`（RB1）のプレイ用の続行規約 `PC-RAINBOW-AS-TYPED-OWN-FIELD@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR166@1`（CS-KYUURA-PLAY-TR165@1 の 117 規約のうち、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 をこの規約に入れかえた 117 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE4 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr166-v0.568.md](play-convention-tr166-v0.568.md)
- v0.569（2026-12-30。0.569.0）: ワザの説明が失敗を決めるワザでも、続行規約があれば、クチバシティジムのコインをワザの説明の処理の前に投げる（`resolution.flow._stadium_coin_order`）。停止コード `UNRESOLVED_VERMILION_GYM_ATTACK_ORDER`（VM1）のプレイ用の続行規約 `PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR167@1`（CS-KYUURA-PLAY-TR166@1 の 117 規約のうち、PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 をこの規約に入れかえた 117 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE7 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr167-v0.569.md](play-convention-tr167-v0.569.md)
- v0.570（2026-12-30。0.570.0）: 1 匹のポケモンに違う「ダメージを受けたとき」の効果が 2 つ以上あるとき、続行規約があれば、持ち主が次に処理する効果を選ぶ（新しい決定 `deferred_effect`。`resolution.kernel.fire_ordered`）。停止コード `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS`（C34・C35）のプレイ用の続行規約 `PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR168@1`（CS-KYUURA-PLAY-TR167@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 をこの規約に入れかえた 117 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE5 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr168-v0.570.md](play-convention-tr168-v0.570.md)
- v0.571（2026-12-30。0.571.0）: 1 匹のポケモンの同じ「ダメージを受けたとき」の効果が、1 つのワザの 2 つのダメージで 2 回はたらくとき、続行規約があれば、受けた順に 1 回ずつ処理する（`resolution.kernel._held_together`・`fire_ordered`）。停止コード `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS`（C35・S7）のプレイ用の続行規約 `PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR169@1`（CS-KYUURA-PLAY-TR168@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 をこの規約に入れかえた 117 規約）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE6 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr169-v0.571.md](play-convention-tr169-v0.571.md)
- v0.572（2026-12-30。0.572.0）: 変身しているポケモンの力を「まきちらせ!ベトベトガス」が消したとき、続行規約があれば、もどる理由 `power_suppressed` で、処理の終わりにメタモンにもどす（`effects.super_transform_reason`・`settle_super_transforms`）。停止コード `UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM`（SV4）のプレイ用の続行規約 `PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR170@1`（CS-KYUURA-PLAY-TR169@1 の 117 規約 + 1）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE10 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr170-v0.572.md](play-convention-tr170-v0.572.md)
- v0.573（2026-12-30。0.573.0）: 「オールクリア」で、続行規約があれば、［へんしょく］で変えた色の記録を消し（新しいログ `type_shift_removed`）、プレイヤー・場の全体に続く効果は残す（`resolution.programs.all_clear_question`・`CureAllPokemon`）。停止コード `UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS`（ZC1）のプレイ用の続行規約 `PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR171@1`（CS-KYUURA-PLAY-TR170@1 の 118 規約 + 1）に入れた。2026-12-30 の利用者の決定（決定用の一覧の AE9 の案 A）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr171-v0.573.md](play-convention-tr171-v0.573.md)
- v0.574（2026-12-30。0.574.0）: うらのカード（マチスの秘策）を効果の対象に選び、「たねポケモン」でなくトラッシュしたあとの残りの処理を加える。エンジンの未対応の対応。［エネエネ］と超エネルギーリムーブの代償は、文面で決まらないので断るまま。文書: [face-down-lost-target-v0.574.md](face-down-lost-target-v0.574.md)
- v0.575（2026-12-30。0.575.0）: お上品攻撃の減らす量の決定（`damage_reduction`）を、順に与えるダメージの並び・前の要素がダメージを与えたあとのダメージの要素・返すダメージの枠でも出す（`resolution.programs.suspend_listed_reduction`・`_carried_results`・`resolution.kernel.resume_returned_reduction`）。エンジンの未対応の対応。文書: [polite-attack-decisions-v0.575.md](polite-attack-decisions-v0.575.md)
- v0.576（2026-12-30。0.576.0）: トレーナーの効果の入れ替えへの［まきびし］のダメージで残りHPが「10」になった［ずらかる］のポケモンを、トレーナーを使い終えたあとに山札にもどす（`engine._finish_trainer`）。エンジンの誤りの直し。文書: [spikes-scram-after-trainer-v0.576.md](spikes-scram-after-trainer-v0.576.md)
- v0.577（2026-12-30。0.577.0）: 選んだうらのカードがトラッシュしたあとの処理に、続行規約の経路を加え（`effects.lost_target_lookup`・`PowerEffect.lost_target_path`）、［エネエネ］のつける先がいなくなったら、マルマインのきぜつだけを処理する（`resolution.flow._knock_out_to_energy`）。停止コード `UNSUPPORTED_SECRET_PLAN_LOST_TARGET`（v0.574 の 4 章）のプレイ用の続行規約 `PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR172@1`（CS-KYUURA-PLAY-TR171@1 の 119 規約 + 1）に入れた。2026-12-30 の利用者の決定（v0.574 の文書の 4 章の［エネエネ］、提案のとおり）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr172-v0.577.md](play-convention-tr172-v0.577.md)
- v0.578（2026-12-30。0.578.0）: 「超エネルギーリムーブ」の条件の段階に、選んだうらのカードがトラッシュしたあとの続行規約の経路を加え、相手の段階へ進まずに終える（`effects.DiscardAttachedEnergyTrainer.resume_lost`）。停止コード `UNSUPPORTED_SECRET_PLAN_LOST_TARGET`（v0.574 の 4 章）のプレイ用の続行規約 `PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1` を、新しい開発用の部分的な集合 `CS-KYUURA-PLAY-TR173@1`（CS-KYUURA-PLAY-TR172@1 の 120 規約のうち、PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 をこの規約に入れかえた 120 規約）に入れた。2026-12-30 の利用者の決定（v0.574 の文書の 4 章の「超エネルギーリムーブ」、提案のとおり）で、公式の裁定ではない。既定の集合・今までの集合は今までどおり止まる。文書: [play-convention-tr173-v0.578.md](play-convention-tr173-v0.578.md)
