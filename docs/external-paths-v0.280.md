# v0.280: リポジトリの外の検証の証跡の場所を、固定の `C:/dev/...` から環境変数で決める（Linux への移行の準備）

2026-12-20。エンジン 0.280.0。基点は `main` の `3ae957a`（0.279.0）。

- **変えたもの:** スクリプト・テスト・道具が、リポジトリの外の検証の証跡を `C:/dev/...` の固定のパスで読んでいました。これを、環境変数 `KYUURA_EXTERNAL_ROOT` の下で探すようにしました。`KYUURA_EXTERNAL_ROOT` がなければ、リポジトリの親のフォルダの下で探します。
- **今までの環境では同じ動作です:** リポジトリを `C:/dev/kyuura-engine` に置いた環境では、親のフォルダが `C:/dev` なので、今までと同じ場所を読みます。
- **変えていないもの:** エンジンの動作、ルールの読み方、続行規約・規約の集合・照合値、書き出しの形、カードの登録、証跡の中身と sha256。
- **数値の一覧:** [同名の JSON](external-paths-v0.280.json)。

## 1. 直した場所

| ファイル | 読むもの | 今までのパス |
|---|---|---|
| `scripts/build_play_policy_family_plan.py` | 対戦の道具の発生の記録 `kyuura-engine-play-policy-evidence/census_summary.json` | `C:/dev/kyuura-engine-play-policy-evidence/census_summary.json` |
| `scripts/build_stop_policy_classification.py` | 道具の対戦の記録 `kyuura-engine-verification/` | `C:/dev/kyuura-engine-verification` |
| `tests/test_verification_ai_er9_evidence.py` | 検証用 AI の記録 `kyuura-engine-verification-vai/verifier/runs` | `C:/dev/kyuura-engine-verification-vai/verifier/runs` |
| `tools/verification_ai/run_v0.py` | 使い方の例（`--out`）だけ | `C:/dev/kyuura-engine-verification-vai` |

- **証跡がない環境:** 今までどおりです。台帳の 2 つのスクリプトは、証跡との比べを省いて、台帳の記録で確かめます。証跡を読むテストはスキップします。
- **台帳の記録:** 停止の方針の台帳（`docs/stop-policy-classification.json`）の `evidence.tool_evidence_root` は、場所によらない書き方 `$KYUURA_EXTERNAL_ROOT/kyuura-engine-verification` にしました。置き場所が違う環境でも、同じ台帳になります。
- **残したもの:** 過去の版の文書・台帳の文の中の `C:/dev/...`・`C:\dev\...` は、記録した時点の場所としてそのまま残します。リポジトリの外の証跡のフォルダの中のスクリプトは、この版では直していません。やり直すときは、その中のパスを直す必要があります。

## 2. 使い方

証跡をリポジトリの親のフォルダに置くなら、設定は要りません。別の場所に置くなら、`KYUURA_EXTERNAL_ROOT` にその場所を指定します。

```sh
export KYUURA_EXTERNAL_ROOT=$HOME/kyuura-evidence
PYTHONPATH=. python3 scripts/build_stop_policy_classification.py --check
```

## 3. 検査

- **新しいテスト:** `tests/test_external_paths_v0_280.py` の 8 件。環境変数で場所が変わること・指定がないときと空のときはリポジトリの親のフォルダ・動くコードにドライブ名つきの固定のパスがないこと・台帳の記録・文書を確かめます。
- **証跡がない環境の確かめ:** `KYUURA_EXTERNAL_ROOT` に存在しない場所を指定して、証跡を読むテスト（`tests/test_verification_ai_er9_evidence.py` の 2 件）がスキップし、台帳の 2 つのスクリプトの `--check` が通ることを確かめました。
- **生成の確かめ:** 停止の方針の台帳（更新の記録 0.280.0 を足し、`tool_evidence_root` を作り直した）・規約の記録・診断の一覧・族ごとの設計案・実装上の仮定・正規化の再検証・合法手 API の設計 2 つを確かめました。
- **全体のテスト:** 454 モジュール・10,396 件。失敗・エラーはありません（スキップ 1 件）。0.280.0（`c3ab6c0`）の Windows で実行しました。Linux ではまだ実行していません。
