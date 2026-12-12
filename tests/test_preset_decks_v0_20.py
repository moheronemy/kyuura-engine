"""v0.20: 固定のデッキ（kyuura_engine.decks）の構築の合法性・読み出しの独立性・正式な対戦開始・対戦の中の動き。

- 構築の規定は p.308「対戦の前に」（60 枚・同じ名前は 4 枚まで（基本エネルギーカードは制限なし）・たねポケモンを入れる）と、進化の規定
  p.309・p.310（進化カードは「○○から進化」の名前のポケモンに重ねる）。どれも既存の記録（docs/rules-2000-02-14.md）を再利用している。
- デッキのカードは、どれもエンジンの照合の記録（kyuura_engine/data/card_verification.json）があるカード（v0.1〜v0.19 で照合済み）。
- 正式な対戦開始（``new_game``）から、決まった手順（tools/preset_deck_games.py。既存の統合テストの手順を再利用）で対戦させ、終わり方を
  分類し、各デッキの狙った動き（ベンチ・エネルギー・進化・トレーナー・ワザ・エナジートランス）が起こったことを数える。勝率は確かめない。
"""

from __future__ import annotations

import copy
import pathlib
import re
import subprocess
import sys
import unittest
from collections import Counter

import kyuura_engine
from kyuura_engine import (
    DEFAULT_EFFECTS, PRESET_DECKS, Phase, PresetDeck, check_invariants, deck_problems, load_card_pool, new_game, preset_deck, preset_deck_ids,
)
from kyuura_engine.cards import read_verification
from tests.log_audit import log_problems, serialization_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import preset_deck_games as driver  # noqa: E402

STAGES = {"stage1": "basic", "stage2": "stage1"}
POOL = load_card_pool()


class DeckConstructionTest(unittest.TestCase):
    """壊れると対戦に使えなくなる条件（構築の規定・対応済み・進化の関係）。"""

    def test_every_preset_is_legal(self):
        """60 枚・同じ名前は 4 枚まで（基本エネルギーは制限なし）・たねポケモンを含む（p.308）。エンジンの検査（deck_problems）でも問題がない。"""
        for deck in PRESET_DECKS.values():
            with self.subTest(deck=deck.deck_id):
                cards = deck.cards()
                self.assertEqual(len(cards), 60)
                names = Counter(POOL.get(c).name_ja for c in cards if not POOL.get(c).is_basic_energy)
                self.assertLessEqual(max(names.values()), 4, names)
                self.assertTrue(any(POOL.get(c).is_basic_pokemon for c in cards))
                self.assertEqual(deck_problems(cards), [])
                self.assertEqual(len({c for c, _ in deck.entries}), len(deck.entries))  # 同じカード id を 2 行に分けない
                self.assertTrue(all(n > 0 for _, n in deck.entries))

    def test_every_card_attack_and_power_is_supported(self):
        """どのカードも対戦に使え、どのポケモンのどのワザ・特殊能力にも実装が登録されている（効果のないワザとして扱っていない）。"""
        for deck in PRESET_DECKS.values():
            for card_id, _ in deck.entries:
                definition = POOL.get(card_id)
                with self.subTest(deck=deck.deck_id, card=card_id):
                    self.assertTrue(POOL.is_playable(card_id), definition.unsupported_reasons)
                    if definition.category == "pokemon":
                        for index, _ in enumerate(definition.attacks):
                            self.assertIsNotNone(DEFAULT_EFFECTS.attack_entry(card_id, index))
                        for index, _ in enumerate(definition.powers):
                            self.assertIsNotNone(DEFAULT_EFFECTS.power_entry(card_id, index))
                    elif definition.category == "trainer":
                        self.assertIsNotNone(DEFAULT_EFFECTS.trainer_entry(card_id))

    def test_evolution_lines_are_complete(self):
        """進化カードは、デッキの中に「○○から進化」の名前の、1 つ前の段階のポケモンがいる（p.309・p.310）。"""
        for deck in PRESET_DECKS.values():
            pokemon = [POOL.get(c) for c, _ in deck.entries if POOL.get(c).category == "pokemon"]
            for d in pokemon:
                if d.stage in STAGES:
                    with self.subTest(deck=deck.deck_id, card=d.id):
                        sources = [s for s in pokemon if s.name_ja == d.evolves_from]
                        self.assertTrue(sources, d.evolves_from)
                        self.assertTrue(all(s.stage == STAGES[d.stage] for s in sources))

    def test_every_card_has_a_verification_record(self):
        """照合済みの記録の再利用の前提: どのカードにもエンジンの照合の記録がある（原典を読み直さずに使う）。"""
        records = read_verification()["cards"]
        for deck in PRESET_DECKS.values():
            for card_id, _ in deck.entries:
                with self.subTest(deck=deck.deck_id, card=card_id):
                    self.assertIn(card_id, records)


class ReadIndependenceTest(unittest.TestCase):
    def test_reading_returns_fresh_values(self):
        """読み出した側がリスト・辞書を変えても、次の読み出しは変わらない。"""
        for deck_id in preset_deck_ids():
            with self.subTest(deck=deck_id):
                deck = preset_deck(deck_id)
                first = deck.cards()
                expected = list(first)
                first.clear()
                counts = deck.counts()
                counts.clear()
                self.assertEqual(deck.cards(), expected)
                self.assertEqual(sum(deck.counts().values()), 60)

    def test_registry_and_decks_cannot_be_changed(self):
        with self.assertRaises(TypeError):
            PRESET_DECKS["x"] = PRESET_DECKS["hitmonchan-dewgong"]
        with self.assertRaises(AttributeError):
            preset_deck("hitmonchan-dewgong").entries = ()
        self.assertIsInstance(preset_deck("venusaur-parasect"), PresetDeck)

    def test_unknown_id_names_the_choices(self):
        with self.assertRaises(KeyError) as ctx:
            preset_deck("no-such-deck")
        self.assertIn("hitmonchan-dewgong", str(ctx.exception))

    def test_user_decks_are_separate_from_test_decks(self):
        """利用者向けのデッキはパッケージにあり、tests/ を読み込まない（テスト用のデッキと混ぜない）。"""
        source = (ROOT / "kyuura_engine" / "decks.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^\s*(from|import)\s+tests", source, re.M))
        # v0.26 で第2版（-v2）を加えた。第1版の 2 つは残す（tests/test_preset_decks_v0_26.py が中身も確かめる）
        self.assertEqual(set(preset_deck_ids()), {"hitmonchan-dewgong", "venusaur-parasect", "hitmonchan-dewgong-v2", "venusaur-parasect-v2"})


class StartGameTest(unittest.TestCase):
    def test_new_game_accepts_every_pairing(self):
        """正式な開始（new_game）にそのまま渡せる。デッキの記録（decklists）は渡したカードと同じ。渡したリストは変わらない。"""
        for a in preset_deck_ids():
            for b in preset_deck_ids():
                with self.subTest(a=a, b=b):
                    decks = (preset_deck(a).cards(), preset_deck(b).cards())
                    before = copy.deepcopy(decks)
                    state = new_game(*decks, seed=3)
                    self.assertIn(state.phase, (Phase.SETUP_PLACEMENT, Phase.SETUP_MULLIGAN_DRAW))
                    self.assertEqual([sorted(d) for d in state.decklists], [sorted(d) for d in decks])
                    self.assertEqual(decks, before)
                    self.assertEqual(check_invariants(state), [])

    def test_example_script_reaches_the_first_turn(self):
        """examples/start_preset_game.py は、先攻の最初の番（MAIN）まで進める（対戦の開始だけの例）。"""
        sys.path.insert(0, str(ROOT / "examples"))
        import start_preset_game as example
        for first in (0, 1):
            for a, b in (("hitmonchan-dewgong", "venusaur-parasect"), ("venusaur-parasect", "hitmonchan-dewgong")):
                with self.subTest(first=first, a=a):
                    state = example.start(a, b, seed=first + 4, first=first)
                    self.assertEqual((state.phase, state.turn_number, state.current_player), (Phase.MAIN, 1, first))
        result = subprocess.run([sys.executable, str(ROOT / "examples" / "start_preset_game.py"), "--list"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("venusaur-parasect", result.stdout)

    def test_version(self):
        """版は pyproject.toml と同じ。v0.20 で 0.20.0、v0.21（突風）で 0.21.0、v0.22（パソコン通信）で 0.22.0、v0.23（エネルギー回収）で 0.23.0、v0.24（ポケモン交換おじさん）で 0.24.0、v0.25（ポケモン育て屋さん）で 0.25.0、v0.26（固定のデッキの第2版）で 0.26.0、v0.27（ストライク）で 0.27.0、v0.28（既存の効果の型で加えたポケモン 10 枚）で 0.28.0、v0.29（既存の効果の型で加えたポケモン 14 枚。kyuura データの採用）で 0.29.0、v0.30（エネルギーをトラッシュしてダメージを与えるワザの共通化とポケモン 5 枚）で 0.30.0、v0.31（v0.30 で保留した 22 枚の一括実装）で 0.31.0、v0.32（山札からベンチに出す・ダメージカウンターでダメージが決まる・与えたぶん回復するワザの 13 枚）で 0.32.0、v0.33（CD4 の再検討と、相手のエネルギーをトラッシュする・コインで失敗する／ダメージを与えられない・控えにもダメージを与えるワザの 15 枚）で 0.33.0、v0.34（バリアーに対するコインの見直し・ダメージのあとの決定をまたぐ処理と 14 枚）で 0.34.0、v0.35（可変枚数のコインの先読み・ダメージの計算の順番の決定と 5 枚）で 0.35.0、v0.36（手順 4 のコイン・「にげる」ことができない効果・自分を山札にもどす効果と 11 枚）で 0.36.0、v0.37（既存の効果の再利用を中心にした 15 枚）で 0.37.0、v0.38（控えへのダメージ・入れ替え・同じコインの複数の効果の 15 枚）で 0.38.0、v0.39（じばく・控えへのダメージ・場のポケモンの数でダメージが決まるワザの 15 枚）で 0.39.0、v0.40（場の数・条件付きの効果・入れ替え・カードの移動の 15 枚）で 0.40.0、v0.41（回復・ダメージカウンターの移動・特殊状態の変化を中心とする 15 枚）で 0.41.0、v0.42（回復・カウンター操作と特殊能力を持つ進化系統を中心とする 15 枚・特殊能力の決定と再開と使用後の処理）で 0.42.0、v0.43（宣言して使う特殊能力 6 つと場に出たときに使う特殊能力 3 つを持つ 9 枚）で 0.43.0、v0.44（検索・進化・1 度だけ使えるワザの 14 枚とトレーナーのサカキ）で 0.44.0、v0.45（条件つきのダメージ・エネルギーの移動とトラッシュ・受けたダメージを返す効果などの 15 枚と GV1 の停止コード）で 0.45.0、v0.46（常にはたらく特殊能力を持つ 8 枚と関連する 3 枚）で 0.46.0、v0.47（なにかの化石・ピッピ人形と化石のポケモン・見えない情報・トレーナーの使用の禁止の 13 枚）で 0.47.0、v0.48（場のポケモンの今有効な最大HP・タイプ・弱点・抵抗力を参照する仕組みと 7 枚）で 0.48.0、v0.49（ワザの出どころを区別する共通の処理と、ナツメのフーディン・メタモン・タケシのキュウコン・思い出させる）で 0.49.0、v0.50（退化の共通の処理と、ミュウ・退化スプレー）で 0.50.0、v0.51（トラッシュのたねポケモンを持ち主のベンチに出す共通の処理と、ナツメのスリーパー・元気のかけら・ポケモンの笛）で 0.51.0、v0.52（場のポケモンを場から手札・山札にもどす共通の処理と、フジろうじん・ポケモン回収・エリカのハクリュー）で 0.52.0、v0.53（山札・トラッシュからカードを選ぶトレーナー 10 枚）で 0.53.0、v0.54（手札の入れ替え・ドロー・情報の確認のトレーナー 10 枚）で 0.54.0、v0.55（すぐに使い終わるトレーナー 16 枚）で 0.55.0、v0.56（相手の決定・番の終わり・期限のある効果のトレーナー 10 枚）で 0.56.0、v0.57（スタジアム 14 枚）で 0.57.0、v0.58（スタジアムの処理を再利用するカード 3 枚と特殊エネルギー 4 枚）で 0.58.0、v0.59（特殊能力を止める効果・エネルギーの扱いを変える 6 枚）で 0.59.0、v0.60（控えへのコイン・ダメージを受けない効果・攻撃するときの特殊能力・相手の効果を受けないダメージの 4 枚）で 0.60.0、v0.61（ワザ・にげる・残りHPではたらく特殊能力とトレーナーのダメージの 4 枚）で 0.61.0、v0.62（前の番のワザの履歴を読むワザ・相手を手札にもどすワザの 5 枚とベロリンガ）で 0.62.0、v0.63（公開・非公開の状態を扱うトレーナー 4 枚）で 0.63.0、v0.64（化石の秘密のイシツブテの系統 3 枚と、「うら」が出るまで投げるコインの先読み）で 0.64.0、v0.65（ワザの最中の任意の決定と、変わり身の術・カスミのドククラゲ・タケシのサイドン）で 0.65.0、v0.66（お上品攻撃・ナツメのESP・カスミの勝負）で 0.66.0、v0.67（マチスの秘策と、先読みのフォールバックの修正）で 0.67.0、v0.68（ガルーラ・キョウのベトベトン・イマクニ？のドードーと、マチスの秘策の受け付けの修正）で 0.68.0、v0.69（kyuura の形式 3 のカードデータへの移行と、拡張パック以外の商品の同じカード 96 枚）で 0.69.0、v0.70（拡張パック以外の商品のポケモン 82 枚。既存の効果の再利用）で 0.70.0、v0.71（拡張パック以外の商品の再録 78 枚。効果の文面の違い）で 0.71.0、v0.72（拡張パック以外の商品のポケモン 43 枚と、再録のなんでもなおし・ポケモン図鑑の扱い）で 0.72.0、v0.73（拡張パック以外の商品の検索・回収・ドローのトレーナー 18 枚）で 0.73.0、v0.74（拡張パック以外の商品のスタジアム 13 枚）で 0.74.0、v0.75（拡張パック以外の商品の、山札・トラッシュのカードを選ぶ・エネルギーをつけるポケモン 15 枚）で 0.75.0、v0.76（拡張パック以外の商品の、持続する効果・ワザの使用の制限を中心とするポケモン 24 枚）で 0.76.0、v0.77（neo 期の拡張パックの、既存の効果の型で表せるカード 52 枚）で 0.77.0、v0.78（悪・鋼エネルギーと、「悪」「鋼」エネルギーを使うポケモン 8 枚）で 0.78.0、v0.79（v0.78 の共通処理の修正と、ポケモン 52 枚）で 0.79.0、v0.80（v0.79 の共通処理の修正と、トレーナー 30 枚）で 0.80.0、v0.81（ポケモンのどうぐ 11 枚・ピントレンズ・常にはたらくスタジアム 3 枚）で 0.81.0、v0.81a（回復したあとの場での判断と、最大HPの到達しうる組み合わせの修正）で 0.81.1、v0.82（エネルギーカードを場からトラッシュする処理の共通化と、リサイクルエネルギー・エコロジム・ポケモン 18 枚）で 0.82.0、v0.83（エコロジムとリサイクルエネルギーの TE2 の修正と、ひかるポケモン・やさしいポケモン 18 枚）で 0.83.0、v0.84（リフレクトシールド・みずかきの修正と、やさしいポケモン 12 枚・ポケモン育て屋夫婦）で 0.84.0、v0.85（進化したときの特殊能力・エネルギーを動かす特殊能力のポケモン 13 枚と、ミラクルエネルギー）で 0.85.0、v0.86（登場・エネルギー・進化への反応 13 枚）で 0.86.0、v0.87（場の移動・ダメージへの反応と、控えの保護・「にげる」の禁止のポケモン 14 枚）で 0.87.0、v0.88（ポケモンのタイプとエネルギーの色を変える特殊能力、色を選ぶ・数えるワザの 11 枚）で 0.88.0、v0.89（対象を選ぶダメージ・選べる回復のポケモン 17 枚）で 0.89.0、v0.90（マーカー・ダメージカウンター以外のカウンターのポケモン 7 枚）で 0.90.0、v0.91（残りのマーカーのポケモン 3 枚とヒノアラシ）で 0.91.0、v0.92（能力の消去・続く制限のポケモン 8 枚）で 0.92.0、v0.93（バトル場をはなれられない効果・続くワザの制限のポケモン 9 枚）で 0.93.0、v0.94（入れ替え・帰還のワザのポケモン 13 枚）で 0.94.0、v0.95（手札・山札を見る効果とカードを動かすポケモン 11 枚）で 0.95.0、v0.96（アンノーン 7 枚と遺跡の石版 2 枚）で 0.96.0、v0.97（kyuura のアンノーンの調査の取り込みとアンノーンI・D・F・[N]・[J]）で 0.97.0、v0.98（アンノーンB・Y・V・G）で 0.98.0、v0.99（アンノーンP・H とタッツー、受けたダメージの場所の履歴）で 0.99.0、v0.100（ドーブル・ムウマ、前の相手の番のワザの記録と直接の「きぜつ」）で 0.100.0、v0.101（ソーナンス・アンノーンK、1 倍の反撃とエネルギーのトラッシュの事前の無効化）で 0.101.0、v0.102（トランセル・バリヤード、弱点・抵抗力の影響を受けない特殊能力の共通の問い合わせ）で 0.102.0、v0.103（ミュウ、無効にする効果の判定に渡す発生元）で 0.103.0、v0.104（回復のワザを持つポケモン 12 枚と、回復の量・対象・とりのぞくかの選択）で 0.104.0、v0.105（回復・山札からの進化・コインの分岐の 5 枚）で 0.105.0、v0.106（数とコインを組み合わせる 11 枚）で 0.106.0、v0.107（コインによる成否・特殊状態・防護の 9 枚）で 0.107.0、v0.108（持続するダメージの変更・特殊状態を参照する 5 枚）で 0.108.0、v0.109（期限つきの被ダメージ時のコインとサイコパニックの 3 枚）で 0.109.0、v0.110（こらえる・こうてつかと、期間つきのきぜつ回避の 2 枚）で 0.110.0、v0.111（場のエネルギーカードの枚数とワザの使用条件の 4 枚）で 0.111.0、v0.112（水エネルギーの個数によるコインとドローの 2 枚）で 0.112.0、v0.113（可変枚数のコインと、山札の検索・つける・場全体のトラッシュの 6 枚）で 0.113.0、v0.114（ベイビィポケモン 13 枚とベイビィの共通のルール・進化）で 0.114.0、v0.115（場・ベンチへのダメージ、対象ごとのコイン、ダメージの配分の 13 枚）で 0.115.0、v0.116（エネルギーの付け替え・ついた時の効果・付属カードの回収と退化の 13 枚）で 0.116.0、v0.117（場の移動・にげる時の反応・条件付きの特殊能力の 13 枚と、マチスの秘策の 1 個体の確かめ）で 0.117.0、v0.118（ナツメのESPと上限なしコインの修正と、上限なしコイン・攻撃時の能力・回復の配分の 9 枚）で 0.118.0、v0.119（受けるダメージの選択・どくとねむり・場の効果の 11 枚）で 0.119.0、v0.120（化石の復活と仮想ワザの供給の 11 枚と、ESPのコピー先のコインの修正）で 0.120.0、v0.121（手札からの登場とワザの使用条件の 9 枚と、なきごえを受けたポケモンの特殊能力のダメージの修正）で 0.121.0、v0.122（アンノーンの併用・化石の進化履歴・退却時の反応の 13 枚と、観測の修正）で 0.122.0、v0.123（名前の訂正の移行とウィンディ 3 枚）で 0.123.0、v0.124（変身の共通ルール・すごいへんしん・わるいはどう）で 0.124.0、v0.125（プクリンの最新の説明・てだすけ）で 0.125.0、v0.126（フラッシュと表向きの山札）で 0.126.0 にした。"""
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'^version = "([^"]+)"', text, re.M).group(1), kyuura_engine.__version__)
        self.assertEqual(kyuura_engine.__version__, "0.254.0")  # v0.132（ヤドキング neo1-049 と、利用者指定の［ちえくらべ］の使うかの選択と投げる時点）で 0.132.0。v0.134（サドン・デスの延長戦の開始）で 0.134.0。v0.135（クイズの答えの拒否による情報漏れの修正）で 0.135.0。v0.136（カードめくりゲームの答えの拒否による情報漏れの修正）で 0.136.0。v0.137（山札から選ぶトレーナーの使う前の拒否による情報漏れの修正）で 0.137.0。v0.138（遺跡の石版の理由の文・エネルギー増幅装置の UPZ2 による情報漏れの修正）で 0.138.0。v0.139（同時のきぜつのサイドを取る順番・HC1 の手順 4 のコイン）で 0.139.0。v0.140（サイドを取る順番の利用者の指定・知らない再開先の拒否）で 0.140.0。v0.141（サイドの順番の件の互換性の例外・期待値・旧状態の拒否の文の整理）で 0.141.0。v0.142（規約集合の識別・版の管理と、対戦への組み込みの基盤）で 0.142.0。v0.143（S2a の続行規約 5 件。開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1）で 0.143.0。v0.144（ポケモンチェックのどくのきぜつで［ずらかる］の力がもどる SC2 の状態の整合の修正）で 0.144.0。v0.145（［ポイズンミスト］とどくの量の続行規約 3 件。開発用の部分的な集合 CS-KYUURA-PLAY-PO@1）で 0.145.0。v0.146（比較の記録の規約集合・キョウの忍者ジムの情報漏れの修正・PO の集合の境界の検証）で 0.146.0。v0.147（秘密の山札の内容で使う前の受理・拒否・理由が変わる処理の修正）で 0.147.0。v0.148（ワザの宣言の前の先読みによる山札の情報漏れの修正）で 0.148.0。v0.149（任意の山札進化の決定の有無と、見えない置いておくカードを含まない候補集合による情報漏れの修正）で 0.149.0。v0.150（山札をさがす効果の決定の有無による情報漏れの、処理の種類ごとの修正）で 0.150.0。v0.151（山札をさがす前の RB2・FC1 が実際の山札を読む情報漏れの修正）で 0.151.0。v0.152（診断の型と情報境界・コマンド実行結果のアダプタ）で 0.152.0。v0.153（完全な再現用記録の収集・構造の検証）で 0.153.0。v0.154（完全な再現用記録の再実行と確認値の照合）で 0.154.0。v0.155（閲覧用記録）で 0.155.0。v0.157（状態スナップショット。v0.156 は仕様だけで版を変えていない）で 0.157.0。v0.158（完全な再現用記録とスナップショットの接続）で 0.158.0。v0.159（U1〜U6 の総合検証と限定の修正）で 0.159.0。v0.160（合法手 API の最小の実装 U7-1）で 0.160.0。v0.161（U7-1 の補完）で 0.161.0。v0.162（U7 の決定の入力の監査）で 0.162.0。v0.163（U7-2 準備の操作とホストの操作）で 0.163.0。v0.164（クライアント向けの最小のアダプタ）で 0.164.0。v0.165（U7-3 番の基本の操作）で 0.165.0。v0.166（U7-4 ワザの宣言）で 0.166.0。v0.167（U7-5a・U7-5b 場のポケモン 1 匹を指す操作）で 0.167.0。v0.168（T-F1 錯乱ジムの借りる確かめの情報漏れの修正）で 0.168.0。v0.169（U7-5c 手札のトレーナー）で 0.169.0。v0.170（U7-5d 場のスタジアム）で 0.170.0。v0.171（U7-5e 宣言する特殊能力）で 0.171.0。v0.172（U7-5f・U7-5g）で 0.172.0。v0.173（CN-1: ReplayCollector・ViewHost の failure の接続）で 0.173.0。v0.174（R-5 の P6: 本人のうらのバトル場のポケモンのにげるの入力）で 0.174.0。v0.175（R-3 の U-R3a: 本人のうらのカードの 2〜3 段の特殊能力の構造の入力）で 0.175.0。v0.176（PT-5e: 山札から引いて試すトレーナー 6 枚の使うための条件を候補で呼ぶ）で 0.176.0。v0.177（PT5E-FROM-STATE-INVARIANT: from_state の共通の状態の確かめ）で 0.177.0。v0.178（UP-5t-C1: 特殊能力の候補の確かめが相手のうらのカードの本当のカードを使ったら unverified）で 0.178.0。v0.179（PT-5t-C1: トレーナーの候補の確かめが相手のうらのカードの本当のカードを使ったら unverified）で 0.179.0。v0.180（F-1: うらのバトル場のワザの候補の保証の文を実装に合わせる）で 0.180.0。v0.181（E12: 回答の指定でおもてにした［KEEP］とエネルギー・リムーブの内部の例外の修正）で 0.181.0。v0.182（ポケモン交換おじさんの見せる 2 枚の出来事に card_id）で 0.182.0。v0.183（client_api の読み取りの要求 log と閲覧者ごとの可視ログの写し）で 0.183.0。v0.184（見せる 17 の呼ぶ箇所の出来事に card_id）で 0.184.0。v0.185（化石の発掘の山札の側の card_id・スロットゲームの束の card_ids）で 0.185.0。v0.186（突風・ポケモンいれかえ・きずぐすりの続行規約 3 件。開発用の部分的な集合 CS-KYUURA-PLAY-TR3@1）で 0.186.0。v0.187（停止の方針の台帳・設計案・実行時の場面の索引を案 B へ同期。テスト・道具だけの語を場面の索引から外す）で 0.187.0。v0.188（R-2 の初回対応: うらのバトル場のワザの宣言にクチバシティジムのコインを示す）で 0.188.0。v0.189（おもてにしたうらの使い手のワザの先読みの複製の元の修正）で 0.189.0。v0.190（R-2 の［めいれい］: うらのバトル場のワザの宣言に自分の場のおもてのポケモンの［めいれい］を示す）で 0.190.0。v0.191（R-2 のアンノーン: うらのバトル場のアンノーンのワザの宣言に別のおもての持ち主の［XXXXX］・［ANGER］を示す）で 0.191.0。v0.192（R-2 のアンノーンの自己持ち主: うらのバトル場のアンノーンX・A のワザの宣言に使い手自身の［XXXXX］・［ANGER］を示す）で 0.192.0。v0.193（C-TF1: 変身で写したワザといっしょに使う力に既存の UNSUPPORTED_TRANSFORM_COPIED_POWER を当て、入力 API で示さない）で 0.193.0。v0.194（C-TF2: ワザの宣言でおもてにした使い手の姿を公開の直後に既存の固定へ足す）で 0.194.0。v0.195（エネルギー回収の 0 枚の答えの続行規約 PC-ENERGY-RETRIEVAL-ZERO と開発用の集合 CS-KYUURA-PLAY-TR4@1）で 0.195.0。v0.196（エナジーへんかんの 0 枚の答えの続行規約 PC-ENERGY-CONVERSION-ZERO と開発用の集合 CS-KYUURA-PLAY-TR6@1）で 0.196.0。v0.197（「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約 PC-T19B-NULLIFIED-STATUS-COIN と開発用の集合 CS-KYUURA-PLAY-TR7@1）で 0.197.0。v0.198（ラッキースタジアムの別の個体の同じ番の使用の続行規約 PC-LUCKY-STADIUM-REPLACEMENT と開発用の集合 CS-KYUURA-PLAY-TR8@1）で 0.198.0。v0.199（ミュウツーのエナジーコントロールで、場のレインボーエネルギーを特殊エネルギーカードとして選べるものから外す）で 0.199.0。v0.200（カメックスのハイドロポンプで、場で「水」を供給するレインボーエネルギーを「水」エネルギーとして数える）で 0.200.0。v0.201（コインで追加するダメージのワザを、ダメージだけを無効にする効果のある相手に使うとき、コインを投げて無効を当てる）で 0.201.0。v0.202（「おもて」の数×のダメージのワザも、ダメージだけを無効にする効果のある相手に、コインを投げて無効を当てる）で 0.202.0。v0.203（きあいのハチマキのコインを、相手のワザのダメージで残りHPがなくなった時点で投げる。同じワザのあとのマヒのコインの場面）で 0.203.0。v0.204（バリアーの相手に、ダメージのあとに特殊状態を決めるコインのワザを使うとき、コインを投げてバリアーが無効にする）で 0.204.0。v0.205（バリアーの相手への、ダメージだけで終わるコインのダメージのワザで、コインを投げてバリアーが無効にする）で 0.205.0。v0.206（バリアーの相手への、ダメージのない効果のコインだけのワザで、コインを投げて効果を与えない）で 0.206.0。v0.207（バリアーの相手への、「おもて」と「うら」で効果の違うコインのワザで、コインを投げてバリアーが防ぐ）で 0.207.0。v0.208（バリアーの相手へのどくばりタックルで、相手へのダメージとどくを防ぎ、自分への 20 は与える）で 0.208.0。v0.209（バリアーの相手へのふしぎなほのおで、自分の炎エネルギーのトラッシュは行い、相手へのダメージと特殊状態を防ぐ）で 0.209.0。v0.210（バリアーの相手へのほねこんぼうで、ほねカウンターの取りのぞきは行い、相手へのダメージとマヒを防ぐ）で 0.210.0。v0.211（バリアーの相手への、特別などくのコインとワザ全体のコインで相手への処理だけを決めるワザで、コインを投げてバリアーが防ぐ）で 0.211.0。v0.212（バリアーの相手への、「おもて」の数のダメージと特殊状態のワザで、コインを投げてバリアーが防ぐ）で 0.212.0。v0.213（バリアーの相手への、移動を禁止するコインのワザで、コインを投げてバリアーが防ぐ）で 0.213.0。v0.214（バリアーの相手への、コインでワザの成否を決めるワザで、コインを投げ、失敗の面は失敗、成功の面はバリアーが防ぐ）で 0.214.0。v0.215（バリアーの相手へのベトベトハンドで、コインを投げ、入れ替えもどくも起こさずに番を進める）で 0.215.0。v0.216（バリアーの相手への、コインで入れ替える残りの 7 つのワザで、コインを投げ、入れ替えの決定を出さずにバリアーが防ぐ）で 0.216.0。v0.217（バリアーの相手への、コインでワザの禁止を決めるワザと、ワザ全体のコインで相手への処理だけを決める 4 つのワザで、コインを投げ、バリアーが防ぐ）で 0.217.0。v0.218（バリアーの相手への［ペイント］・［ミラクルリーフ］で、コインを投げ、選ぶ決定を出さずにバリアーが防ぐ）で 0.218.0。v0.219（「ワザをうけない」相手への、この要素のコインで特殊状態を選ぶ 3 つのワザで、コインを投げ、選ぶ決定を出さずにバリアーが防ぐ）で 0.219.0。v0.220（「ワザをうけない」相手への、この要素のコインで「にげる」・エネルギーをつけることを禁止する 6 つのワザで、コインを投げ、バリアーが禁止を防ぐ）で 0.220.0。v0.221（「ワザをうけない」相手への、この要素のコインで相手のエネルギーカードをトラッシュする 8 つのワザで、コインを投げ、選ぶ決定を出さずにバリアーが防ぐ）で 0.221.0。v0.222（「ワザをうけない」相手への［あくまののろい］・［やきこがす］で、コインを投げ、バリアーがマーカーを防ぐ）で 0.222.0。v0.223（「ワザをうけない」相手への［スミをかける］・［オクタンほう］で、コインを投げ、バリアーがワザを使うときのコインの効果を防ぐ）で 0.223.0。v0.224（「ワザをうけない」相手への、HC3 のまま残った 7 登録で、コインを投げ、守られたポケモンへの効果だけをバリアーが防ぐ）で 0.224.0。v0.225（「ワザをうけない」相手がいる［ふしぎなかおり］で、相手の回復の配分の先からバリアーで守られたポケモンを外す）で 0.225.0。v0.226（［ふしぎなかおり］で、［ひかりのはどう］で守られたポケモンへの回復を、HC3 で止めずにバリアーと同じに防ぐ）で 0.226.0。v0.227（マチスのエレブーの［たいでん］で、トラッシュに雷エネルギーカードがあれば 1〜2 枚をつける）で 0.227.0。v0.228（［ひかりのはどう］の相手への、この要素のコインで特殊状態だけを決めるワザで、コインを投げ、特殊状態を防ぐ）で 0.228.0。v0.229（［ひかりのはどう］の相手への、ワザ全体のコインで複数の特殊状態を決めるワザで、コインを投げ、特殊状態を防ぐ）で 0.229.0。v0.230（［ひかりのはどう］の相手への、コインで入れ替え・特殊状態・「にげる」の効果を決める 5 つのワザで、コインを投げ、効果を防ぐ）で 0.230.0。v0.231（［ひかりのはどう］の相手への、コインで移動の禁止・入れ替えだけを決める 12 登録のワザで、コインを投げ、効果を防ぐ）で 0.231.0。v0.232（［ひかりのはどう］の相手への、コインでワザの禁止・エネルギーカードをつける禁止だけを決める 15 登録のワザで、コインを投げ、禁止を防ぐ）で 0.232.0。v0.233（［ひかりのはどう］の相手への、コインでそれ以後ワザを使うときのコインか、マーカーだけを決める 4 登録のワザで、コインを投げ、効果を防ぐ）で 0.233.0。v0.234（［ひかりのはどう］の相手への、コインで相手のエネルギーカードのトラッシュを決める 6 登録のワザで、コインを投げ、トラッシュを防ぐ）で 0.234.0。v0.235（［ひかりのはどう］の相手への、コインで選ぶ特殊状態を決める 4 登録のワザで、コインを投げ、特殊状態を防ぐ）で 0.235.0。v0.236（［ひかりのはどう］の相手への、コインでダメージカウンターをのせる 3 登録のワザで、コインを投げ、ダメージカウンターを防ぐ）で 0.236.0。v0.237（［ひかりのはどう］の相手への、ワザを使ったポケモン自身への処理もある 4 登録のワザで、自分への処理は行い、コインを投げ、相手への特殊状態を防ぐ）で 0.237.0。v0.238（［ひかりのはどう］の相手への、HC3 のまま残った 4 登録のワザで、ダメージは与え、コインを投げ、手札・山札にもどす効果・入れ替え・エネルギーのつけ替えを防ぐ）で 0.238.0。v0.239（［みちづれ］で双方がきぜつし、勝ちの条件を満たすのが片方だけなら、HC2 で止めずに同時のきぜつとして処理する）で 0.239.0。v0.240（こんらん状態のゴースの［みちづれ］の「超」エネルギーカードのトラッシュを、こんらんのコインのあとのワザの効果にする）で 0.240.0。v0.241（マチスのマルマインの［ショックボム］を、弱点・抵抗力を計算せずそれぞれ 20 ダメージにする）で 0.241.0。v0.242（［ファイナルビーム］・［わんぱくパンチ］・［わるいねぞう］の特殊能力のダメージに弱点・抵抗力を計算しない）で 0.242.0。v0.243（C18 で双方がきぜつし、勝ちの条件を満たすのが片方だけなら、止めずに同じきぜつの処理で扱う）で 0.243.0。v0.244（C18 で 2 匹のきぜつで双方とも勝ちの条件を満たさないなら、止めずに同じきぜつの処理で扱う）で 0.244.0。v0.245（C18・HC2 で双方が勝ちの条件を満たす場合も止めず、同じきぜつの処理で扱って勝ち負けの表で決める）で 0.245.0。v0.246（W24・S37 で、同じきぜつの判定のほかの効果がなければ止めず、同じきぜつの処理で扱う）で 0.246.0。v0.247（C18・W24・S37 で、同じきぜつの判定のほかの効果が学習装置 1 件だけなら止めず、学習装置の決定のあと同じきぜつの処理で扱う）で 0.247.0。v0.248（同じ対戦ポケモンのきぜつに同じ持ち主の学習装置だけが複数候補なら止めず、持ち主が選ぶ順に 1 つずつ答えたあと同じきぜつの処理で扱う）で 0.248.0。v0.249（学習装置で選べるものを基本エネルギーカードだけにし、場のレインボーエネルギーを入れない）で 0.249.0。v0.250（きぜつする対戦ポケモンが［でんせつのからだ］なら学習装置の決定を出さずにきぜつの処理に進む）で 0.250.0。v0.251（わるいデンリュウの［かんでん］で、はたらきうる個体が 2 匹以上でも 1 匹分だけはたらき 10 ダメージにする）で 0.251.0。v0.252（ナツメのバリヤードの［てじな］で、手札をもどす答えを受け付けて確定し、もどしたあと実際に足りないときだけ FC1 の途中停止にする）で 0.252.0。v0.253（ポケモンチェックの「どく」だけで両方のプレイヤーのポケモンがきぜつするとき、止めずに両方をきぜつさせ、サイド・勝ち負け・交代に進む）で 0.253.0。v0.254（ポケモンチェックの 1 で、悪エネルギーのダメージにより、きのみの条件を満たすかだけが変わるとき、止めずに悪エネルギーを先に処理する）で 0.254.0


class PresetDeckGamesTest(unittest.TestCase):
    """正式な対戦開始から、席を入れかえて 10 局ずつ（合計 20 局）。tools/preset_deck_games.py の手順。"""

    GAMES = 10
    KNOWN = {"game_over", "sudden_death", "halted", "step_limit", "unexpected_rejection", "internal_error"}

    @classmethod
    def setUpClass(cls):
        cls.results = driver.run(cls.GAMES, keep_state=True)
        cls.summary = driver.summarize([{k: v for k, v in r.items() if k not in ("state", "commands")} for r in cls.results])

    def test_every_game_is_classified_and_none_failed_internally(self):
        """どの局も分類のどれかに入り（落とさない）、内部エラー・想定外の拒否はない。"""
        outcomes = Counter(r["outcome"] for r in self.results)
        self.assertEqual(sum(outcomes.values()), 2 * self.GAMES)
        self.assertLessEqual(set(outcomes), self.KNOWN)
        self.assertEqual(outcomes["internal_error"], 0, [r.get("error") for r in self.results])
        self.assertEqual(outcomes["unexpected_rejection"], 0, [r.get("error") for r in self.results])

    def test_intended_moves_happen(self):
        """各デッキの狙った動きが起こる（1 回も起こらない試験を成功と数えない）。"""
        games_with = self.summary["games_with"]
        expected = {
            driver.DECK_A: ["bench_played", "attach_FIGHTING", "attach_WATER", "evolve_PMCG1-030", "attack_PMCG1-058#0", "attack_PMCG1-058#1",
                            "attack_PMCG1-030#0", "attack_PMCG1-030#1"],
            driver.DECK_B: ["bench_played", "attach_GRASS", "evolve_PMCG1-008", "evolve_PMCG1-011", "evolve_PMCG2-010", "energy_trans",
                            "attack_PMCG2-010#0", "attack_PMCG1-011#0"],
        }
        trainers = ["PMCG1-077", "PMCG1-074", "PMCG1-071", "PMCG1-073", "PMCG1-081", "PMCG1-079"]
        for deck, keys in expected.items():
            for key in keys + [f"trainer_{t}" for t in trainers]:
                with self.subTest(deck=deck, key=key):
                    self.assertGreater(games_with[deck].get(key, 0), 0)
        self.assertGreater(self.summary["policy"].get("attach_bench_growing", 0), 0)

    def test_final_states_pass_the_audits(self):
        for r in self.results:
            state = r["state"]
            with self.subTest(seed=r["seed"], decks=r["decks"]):
                self.assertEqual(check_invariants(state), [])
                self.assertEqual(log_problems(state), [])
                self.assertEqual(serialization_problems(state), [])

    def test_games_are_reproducible(self):
        """同じ席・同じ seed なら同じ結果（終わり方・手数・各デッキの動き）。"""
        for r in self.results[:: self.GAMES // 2]:
            again = driver.play(tuple(r["decks"]), r["seed"])
            with self.subTest(seed=r["seed"], decks=r["decks"]):
                for key in ("outcome", "steps", "turns", "per_deck", "conditions"):
                    self.assertEqual(again.get(key), r.get(key))


if __name__ == "__main__":
    unittest.main()
