"""v0.257（docs/play-convention-tr10-v0.257.md）: 説明が決まった数のカード・ポケモンを選ばせるとき、選べるものが足りない場面（FC1）のプレイ用の続行規約
PC-STATED-CARDS-SHORT@1（開発用の集合 CS-KYUURA-PLAY-TR10@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2「あるだけ処理する」のうち D9。選べるものが 0 のトレーナーは使えない）。明示的に選んだ
TR10 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（FC1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。既存の版のテストの盤面を使う。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・事例ごとの照会）
- 厳密側（既定の集合と TR9）は、トレーナー 8 枚・ワザの要素 9 つとも今のまま FC1（てじなは途中停止）
- TR10 の受理: 1 つ以上あれば、規約の記録のあとに、あるだけの処理。足りる使用は記録なし（既定の集合と同じログ）
- 選べるものが 0: トレーナーは規約による不正な操作（カードは手札のまま）。ワザはその内容を処理しない。エネルギーアークは選ばずに山札を切る
- 範囲の外の停止（0 枚の答え GS1）は TR10 でも同じ
- 保存と復元・候補 API と直接のコマンド・ログの監査（改ざんの検出）
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.engine import check_invariants, new_game
from kyuura_engine.errors import IllegalActionError, UnsupportedError
from kyuura_engine.serialize import FORMAT_VERSIONS, state_to_dict
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_continuous_powers_v0_46 as S46
from tests import test_deck_search_stop_oracles_v0_151 as S151
from tests import test_fossil_basic_virtual_attacks_v0_120 as S120
from tests import test_fossil_hidden_info_v0_47 as S47
from tests import test_instant_trainers_v0_55 as S55
from tests import test_light_powers_evolution_v0_84 as S84
from tests import test_neo_trainer_components_v0_80 as S80
from tests import test_search_energy_pokemon_v0_75 as S75
from tests import test_search_evolution_once_attacks_v0_44 as S44
from tests import test_search_retrieval_v0_53 as S53
from tests import test_variable_coins_search_attachments_v0_113 as S113
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
LATEST = max(FORMAT_VERSIONS)
TR10 = ("CS-KYUURA-PLAY-TR10", 1)
TR9 = ("CS-KYUURA-PLAY-TR9", 1)
CONV_ID = "PC-STATED-CARDS-SHORT"
FC1 = "UNRESOLVED_STATED_CARDS_SHORT"
PUBLIC, DECK = FC1 + "#public-counts", FC1 + "#deck-contents"
NONE_CODE = "NO_CARDS_FOR_STATED_COUNT"
GS1 = "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE"
STRICT_SETS = (C.DEFAULT_SET, TR9)
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W, F, G, LT = H.WATER, H.FIRE, H.GRASS, H.LIGHTNING
MAINTENANCE, SUPER_REMOVAL = S53.MAINTENANCE, S55.SUPER_ENERGY_REMOVAL
ARK, AMPLIFIER, MARY, QUIZ_2, SECRET, CARD_FLIP = S80.ENERGY_ARK, S80.ENERGY_AMPLIFIER, S80.MARY, S80.QUIZ_2, S80.SECRET_ACTIVITY, "neo1-080"
# 既存の集合の照合値（v0.142〜v0.256 の固定の値。この版で変えない）
EXISTING_SET_DIGESTS = {
    ("CS-KYUURA-CURRENT", 1): "sha256:9a9b95c689d86fa01a5b710984560efda3c08f4dbf1d7c6218094ac8666f3cee",
    ("CS-KYUURA-LEGACY-UNRECORDED", 1): "sha256:abf39e6d87755507a9169537608596246f4ed9a9bf0c2e8794ffa44a97742407",
    ("CS-KYUURA-PLAY-S2A", 1): "sha256:b317a3f050206577bff35ac05c87fdb4224ee28c6c0222e4e7f8460b5e9410c4",
    ("CS-KYUURA-PLAY-PO", 1): "sha256:06d512194feee1857319f0c765ab2162d5259e4519895ed057d176d15fc43528",
    ("CS-KYUURA-PLAY-TR3", 1): "sha256:a7b800cff2a8614d7b181cc3a8a39f68ec4e17be9ceab0a04e75a48c4358ffb4",
    ("CS-KYUURA-PLAY-TR4", 1): "sha256:15af975a643c8d5844bf76e0a85ab20020ca331b01c463aeb344047806435552",
    ("CS-KYUURA-PLAY-TR6", 1): "sha256:aa53bc52cfc1d2193a3e1692efc585cf7daef23251c5d08dd09d7e554cf6ead2",
    ("CS-KYUURA-PLAY-TR7", 1): "sha256:4ee438eac0d76a1ec4fed207764fb0741c21b50f138ae3c699d73d7d6d828c45",
    ("CS-KYUURA-PLAY-TR8", 1): "sha256:27dfe27ac1fcc1d25639cecd4bb7d2f95d96f60ddb07e6f32262c7ad01085b01",
    ("CS-KYUURA-PLAY-TR9", 1): "sha256:6d8ff7f9ee82cbda8525ed761e14497a5dca9b6210c1f6ba92a89dd0723e6eff",
}


def under(state, key=TR10):
    if key != C.DEFAULT_SET:
        state.conventions = C.registered_identity(key)
    return state


def snap(state):
    return (json.dumps(state_to_dict(state, format_version=LATEST), sort_keys=True, ensure_ascii=False),
            json.dumps([dict(e) for e in state.log], sort_keys=True, ensure_ascii=False), repr(state.rng.getstate()))


def audited(test, state):
    test.assertEqual(check_invariants(state), [])
    test.assertEqual(serialization_problems(state), [])
    test.assertEqual(observation_problems(state), [])
    test.assertEqual(s2a_problems(state), [])


def new_events(before, after, kind=None):
    return [dict(e) for e in after.log[len(before.log):] if kind is None or e["kind"] == kind]


def kinds(before, after):
    return [e["kind"] for e in new_events(before, after)]


def answer(state, choices):
    d = state.decision
    return apply_kernel(state, ResolveDecision(d.player, d.id, tuple(choices)))


def finish(state):
    """残りの決定を、選べるものの先頭から、選ぶ数（最小）だけ選んで進める。"""
    while state.decision is not None:
        state = answer(state, state.decision.options[:state.decision.min_choices])
    return state


def rejects(test, state, command, code=FC1, error=UnsupportedError):
    before = snap(state)
    with test.assertRaises(error) as caught:
        apply_kernel(state, command)
    test.assertEqual(caught.exception.code, code)
    test.assertEqual(snap(state), before)  # 状態・ログ・乱数は変わらない
    return caught.exception


def unusable(test, state, command):
    """規約による不正な操作（選べるものが 0 のトレーナー。カードは手札のまま）。"""
    error = rejects(test, state, command, NONE_CODE, IllegalActionError)
    test.assertEqual(error.convention, CONV_ID + "@1")


def the_record(test, before, after, scene=PUBLIC):
    """新しいログの規約の記録（ちょうど 1 つ）の (使ったプレイヤー, 領域の持ち主, 必要な数, 選べる数, 処理する数) と発生元。"""
    (record,) = new_events(before, after, "convention_applied")
    test.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, scene, FC1))
    return (record["player"], record["target_owner"], record["required"], record["available"], record["processed"]), record["source"]


def play_first(state):
    return PlayTrainer(0, state.players[0].hand[0])


def play(state):
    return apply_kernel(state, play_first(state))


# ---------------------------------------------------------------- 盤面（トレーナー 8 枚・ワザの要素 9 つ）


def maintenance(others, key=TR10):
    return under(S53.board([MAINTENANCE, *others], deck=[W] * 5), key)


def super_removal(active, bench, key=TR10, own=(F,)):
    return under(S55.board([SUPER_REMOVAL], active=S55.mon(S55.HITMONCHAN, own), opponent_active=S55.mon(S55.HITMONCHAN, active),
                           opponent_bench=[S55.mon(S55.RATTATA, bench)]), key)


def ark(deck, key=TR10, coins=(HD, HD)):
    return with_coin_results(under(S80.board([ARK], deck=deck), key), *coins)


def mary(hand, deck, key=TR10):
    return under(S80.board([MARY, *hand], deck=deck), key)


def twister(energy, key=TR10):
    """キングドラの「たつまき」（「おもて」の数ぶんのエネルギーカードを相手からトラッシュ）。"""
    return with_coin_results(under(S120.table(S120.kingdra(energy=(W,) * 4), opponent=S120.spec(H.HITMONCHAN, energy)), key), HD, HD)


def solar(bench, key=TR10):
    """エリカのフシギバナの「かくさんソーラービーム」（相手の控えポケモンを 2 匹選ぶ）。"""
    return under(S46.board(S46.mon(S46.ERIKAS_VENUSAUR, (G,) * 4), opponent_bench=bench), key)


def wisp(discard, key=TR10, coins=(HD, HD, TL)):
    """カツラのロコンの「おにびあつめ」（「おもて」の数ぶんの「炎」エネルギーカードをトラッシュから）。"""
    return with_coin_results(under(S75.board([], active=S75.m(S75.BLAINES_VULPIX_GD5, (S75.FIRE,)), discard=discard), key), *coins)


def egg(hand, key=TR10):
    """_____のラッキーの「ラッキーたまご」の「うら」（手札からカードを 2 枚選び、山札にもどして、よく切る）。"""
    return with_coin_results(under(S44.board(S44.mon(S44.BLANK_CHANSEY, (S44.F,)), hand=hand), key), TL)


def trick(deck, key=TR10):
    """ナツメのバリヤードの「てじな」（もどしたのと同じ枚数の基本エネルギーカードを山札から）。手札は 2 枚。"""
    return under(S151.trick(deck), key)


def surprise(opponent_hand, key=TR10):
    """マチスのイーブイの「おどろかす」（相手の手札から 1 枚）。"""
    return under(S47.board(S47.mon(S47.LT_SURGES_EEVEE, (W,)), opponent_hand=opponent_hand), key)


def bubble(key=TR10):
    """やさしいマリルリの「バブルジャンプ」（エネルギーカードを 2 枚はがしてつけ替える）。v0.84 の盤面: 30 ダメージのあとの［だつりょくえき］の「おもて」で 1 枚トラッシュされ、
    ついているエネルギーカードが 1 枚になる。"""
    state = S84.board(S84.mon(H.LIGHT_AZUMARILL, (W, S84.DCE), evolved_from=H.MARILL_NEO1), bench=(H.RATTATA,),
                      opponent=S84.mon(H.KOGAS_MUK, (G,), evolved_from=H.KOGAS_GRIMER))
    return with_coin_results(under(state, key), HD, HD)


def attract(deck, key=TR10, coins=(HD, HD, HD)):
    """デンリュウの「ゆうでん」（「おもて」の数ぶんの「雷」エネルギーカードを山札から）。"""
    state = S113.board(S113.mon(S113.AMPHAROS, (LT,)), bench=(S113.mon(H.PIKACHU), H.RATTATA), opponent=S113.mon(S113.CHANSEY), deck=deck)
    return with_coin_results(under(state, key), *coins)


def belly(deck, key=TR10):
    """ニョロゾの「はらだいこ」（山札から基本エネルギーカードを 2 枚）。"""
    return under(S151.belly_drum(deck), key)


class RegistrationTest(unittest.TestCase):
    def test_tr10_set_members_and_digests(self):
        spec = C.SETS[TR10]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr9 = C.SETS[TR9]
        self.assertEqual(len(tr9.members), 28)
        self.assertEqual(spec.members, tr9.members + ((CONV_ID, 1),))  # TR9@1 の 28 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR10])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval, convention.scenes), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED, (PUBLIC, DECK)))
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual(sorted(C.scenes_for_code(FC1)), sorted([PUBLIC, DECK]))  # FC1 の事例は 2 つ。規約は両方
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if PUBLIC in c.scenes or DECK in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_needs_the_case_and_only_in_tr10(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1), ("CS-KYUURA-PLAY-TR3", 1), ("CS-KYUURA-PLAY-TR8", 1)):
            with self.subTest(key=key):
                state = maintenance([H.POTION], key)
                for case in (E.STATED_PUBLIC_CASE, E.STATED_DECK_CASE):
                    self.assertIsNone(E.stated_short_continuation(state, case))
                self.assertIsNone(E.stated_limit(state, 2, 1, E.STATED_PUBLIC_CASE))
        state = maintenance([H.POTION])
        self.assertIsNone(C.continuation_for(state, FC1))  # 事例を渡さなければ、コードだけで規約を決めない
        for case, scene in ((E.STATED_PUBLIC_CASE, PUBLIC), (E.STATED_DECK_CASE, DECK)):
            lookup = E.stated_short_continuation(state, case)
            self.assertEqual((lookup.convention, lookup.scene), ((CONV_ID, 1), scene))
        self.assertEqual([E.stated_limit(state, 2, n, E.STATED_PUBLIC_CASE) for n in (0, 1, 2, 3)], [0, 1, 2, 2])

    def test_new_game_only_when_selected(self):
        deck = H.expand_decklist({H.DRATINI: 4, H.LIGHTNING: 56})
        self.assertEqual(new_game(deck, deck, 1).conventions.key, C.DEFAULT_SET)
        self.assertEqual(new_game(deck, deck, 1, conventions="CS-KYUURA-PLAY-TR10@1").conventions, C.registered_identity(TR10))

    def test_engine_does_not_branch_on_the_convention_name(self):
        """エンジンの処理は停止コードの事例で照会する（規約の ID で分岐しない）。規約の ID が出るのは登録（conventions.py）だけ。"""
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    """厳密側（既定の集合）と既存の集合（TR9）は、どの箇所も今のまま FC1 で止まる。"""

    def test_trainers_stop_as_before(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                for state in (maintenance([H.POTION], key), maintenance([], key), super_removal((F,), (W,), key), super_removal((), (), key),
                              ark([W, H.RATTATA], key), under(S80.board([AMPLIFIER, H.POTION]), key), mary([], [W], key), mary([], [], key),
                              under(S80.board([QUIZ_2]), key), under(S80.board([CARD_FLIP], opponent_prizes=0), key),
                              under(S80.board([SECRET], opponent_hand=()), key)):
                    rejects(self, state, play_first(state))
                state = super_removal((F, F), (W,), key)
                selecting = answer(play(state), state.players[0].active.energy[:1])
                rattata = selecting.players[1].bench[0].pokemon_id
                self.assertEqual((selecting.decision.options, selecting.decision.context_value("unresolved_choices")),
                                 (tuple(p.pokemon_id for p in selecting.players[1].in_play()), (rattata,)))
                rejects(self, selecting, ResolveDecision(0, selecting.decision.id, (rattata,)))

    def test_attacks_stop_as_before(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                rejects(self, twister((F,), key), UseAttack(0, 1))
                rejects(self, solar((S46.RATTATA,), key), UseAttack(0, 1))
                rejects(self, wisp([F, W], key), UseAttack(0, 1))
                rejects(self, egg([H.POTION], key), UseAttack(0, 0))
                rejects(self, egg([], key), UseAttack(0, 0))
                rejects(self, surprise([], key), UseAttack(0, 0))
                rejects(self, bubble(key), UseAttack(0, 1))
                rejects(self, attract([LT, W, W, W], key), UseAttack(0, 0))
                rejects(self, belly([G] + [H.RATTATA] * 3, key), UseAttack(0, 0))
                asked = apply_kernel(trick([G] + [H.RATTATA] * 3, key), UseAttack(0, 0))
                halted = answer(asked, asked.decision.options[:2])
                self.assertEqual((halted.phase, halted.halt.code), (Phase.HALTED, FC1))  # てじなは、もどしたあとの途中停止（v0.252）

    def test_hosted_game_reports_the_unresolved_ruling(self):
        state = maintenance([H.POTION], C.DEFAULT_SET)
        result = A.HostedGame(state.clone()).submit(play_first(state), submitter=0)
        self.assertEqual((result.outcome, result.diagnosis.diagnostic_id), (D.REJECTED, FC1))


class TrainerTest(unittest.TestCase):
    def test_maintenance_returns_what_the_hand_has(self):
        state = maintenance([H.POTION])
        asked = play(state)
        self.assertEqual(the_record(self, state, asked), ((0, 0, 2, 1, 1), MAINTENANCE))
        self.assertEqual((asked.decision.kind, asked.decision.min_choices, asked.decision.max_choices, len(asked.decision.options)), ("hand_to_deck", 1, 1, 1))
        done = finish(asked)
        self.assertEqual(kinds(asked, done), ["hand_to_deck", "shuffle", "draw", "discard_trainer"])  # もどす → 切る → 1 枚引く（説明のとおり）
        self.assertEqual(len(new_events(asked, done, "hand_to_deck")[0]["cards"]), 1)
        audited(self, done)

    def test_maintenance_with_enough_cards_writes_no_record(self):
        done = finish(play(maintenance([H.POTION, H.POTION])))
        strict = finish(play(maintenance([H.POTION, H.POTION], C.DEFAULT_SET)))
        self.assertEqual([e for e in done.log if e["kind"] == "convention_applied"], [])
        self.assertEqual([dict(e) for e in done.log], [dict(e) for e in strict.log])  # 足りる使用は厳密側と同じ処理

    def test_trainers_with_nothing_to_choose_cannot_be_used(self):
        """選べるものが 0（使う前に公開の情報で分かる）: 使えない。カードは手札のまま。記録を書かない。"""
        for label, state in (("maintenance", maintenance([])), ("super_removal", super_removal((), ())), ("amplifier", under(S80.board([AMPLIFIER, H.POTION]))),
                             ("mary", mary([], [])), ("quiz_2", under(S80.board([QUIZ_2]))), ("card_flip", under(S80.board([CARD_FLIP], opponent_prizes=0))),
                             ("secret", under(S80.board([SECRET], opponent_hand=())))):
            with self.subTest(label):
                unusable(self, state, play_first(state))
                result = A.HostedGame(state.clone()).submit(play_first(state), submitter=0)
                self.assertEqual(result.outcome, D.REJECTED)

    def test_super_energy_removal_takes_the_single_card(self):
        state = super_removal((F,), ())
        selecting = answer(play(state), state.players[0].active.energy[:1])
        active = selecting.players[1].active
        # はがせるカードが 0 枚のポケモンは選べるものに入らない。1 枚のポケモンは選べる
        self.assertEqual((selecting.decision.options, selecting.decision.context_value("unresolved_choices", ())), ((active.pokemon_id,), ()))
        choosing = answer(selecting, (active.pokemon_id,))
        self.assertEqual(the_record(self, selecting, choosing), ((0, 1, 2, 1, 1), SUPER_REMOVAL))
        self.assertEqual((choosing.decision.options, choosing.decision.min_choices, choosing.decision.max_choices), (tuple(active.energy), 1, 1))
        done = finish(choosing)
        self.assertEqual(done.players[1].active.energy, [])
        self.assertEqual(kinds(choosing, done), ["trainer_discard_energy", "discard_trainer"])
        audited(self, done)

    def test_super_energy_removal_two_cards_is_unchanged(self):
        state = super_removal((F, F), (W,))
        selecting = answer(play(state), state.players[0].active.energy[:1])
        active, rattata = selecting.players[1].active, selecting.players[1].bench[0]
        self.assertEqual(selecting.decision.options, (active.pokemon_id, rattata.pokemon_id))  # 2 枚のポケモンも 1 枚のポケモンも選べる
        choosing = answer(selecting, (active.pokemon_id,))
        self.assertEqual(new_events(selecting, choosing, "convention_applied"), [])
        self.assertEqual((choosing.decision.min_choices, choosing.decision.max_choices), (2, 2))
        short = answer(selecting, (rattata.pokemon_id,))
        self.assertEqual(the_record(self, selecting, short)[0], (0, 1, 2, 1, 1))

    def test_energy_ark_takes_what_the_deck_has(self):
        state = ark([W, H.RATTATA])
        asked = play(state)
        self.assertEqual(new_events(state, asked, "convention_applied"), [])  # 記録は、見せる前（答えのあと）
        self.assertEqual((asked.decision.kind, asked.decision.min_choices, asked.decision.max_choices, len(asked.decision.options)), ("search_deck", 1, 1, 1))
        done = finish(asked)
        self.assertEqual(the_record(self, asked, done, DECK), ((0, 0, 2, 1, 1), ARK))
        self.assertEqual(kinds(asked, done), ["convention_applied", "reveal_from_deck", "shuffle", "discard_trainer"])
        audited(self, done)

    def test_energy_ark_with_no_basic_energy_only_shuffles(self):
        """山札の中身で決まる場面は、使う前に断らない。選べるカードが 0 なら、選ばずに山札を切る。"""
        state = ark([H.RATTATA], coins=(HD, TL))
        done = play(state)
        self.assertEqual(the_record(self, state, done, DECK), ((0, 0, 1, 0, 0), ARK))
        self.assertEqual(kinds(state, done), ["play_trainer", "coin_flip", "coin_flip", "convention_applied", "shuffle", "discard_trainer"])
        audited(self, done)
        tails = play(ark([H.RATTATA], coins=(TL, TL)))  # 「おもて」が 0 なら、今までどおり何もしない
        self.assertEqual([e["kind"] for e in tails.log if e["kind"] in ("convention_applied", "shuffle")], [])

    def test_energy_ark_with_enough_cards_writes_no_record(self):
        state = ark([W, W, H.RATTATA])
        done = finish(play(state))
        self.assertEqual(new_events(state, done, "convention_applied"), [])
        self.assertEqual(len(new_events(state, done, "reveal_from_deck")), 2)

    def test_mary_returns_what_the_hand_has_after_drawing(self):
        for hand, deck in (([], [W]), ([H.POTION], [])):
            with self.subTest(hand=hand, deck=deck):
                state = mary(hand, deck)
                asked = play(state)
                self.assertEqual(the_record(self, state, asked), ((0, 0, 2, 1, 1), MARY))
                self.assertEqual(len(asked.players[0].hand), 1)
                done = finish(asked)
                self.assertEqual(kinds(asked, done), ["hand_to_deck", "shuffle", "discard_trainer"])
                audited(self, done)


class AttackTest(unittest.TestCase):
    def test_twister_discards_what_is_attached(self):
        state = twister((F,))
        asked = apply_kernel(state, UseAttack(0, 1))
        self.assertEqual(the_record(self, state, asked)[0], (0, 1, 2, 1, 1))
        self.assertEqual((asked.decision.kind, asked.decision.min_choices, asked.decision.max_choices), ("discard_opponent_energy", 1, 1))
        done = finish(asked)
        self.assertEqual(len(new_events(asked, done, "discard_attached_energy")), 1)
        self.assertEqual(done.players[1].active.energy, [])
        audited(self, done)
        enough = apply_kernel(twister((F, F)), UseAttack(0, 1))
        self.assertEqual([e for e in enough.log if e["kind"] == "convention_applied"], [])

    def test_scatter_beam_hits_the_only_benched_pokemon(self):
        state = solar((S46.RATTATA,))
        asked = apply_kernel(state, UseAttack(0, 1))
        self.assertEqual(the_record(self, state, asked)[0], (0, 1, 2, 1, 1))
        self.assertEqual((asked.decision.min_choices, asked.decision.max_choices, len(asked.decision.options)), (1, 1, 1))
        done = finish(asked)
        self.assertEqual([e["target"] for e in new_events(asked, done, "damage")], ["opponent_bench"])
        audited(self, done)

    def test_will_o_wisp_recovers_what_the_discard_has(self):
        state = wisp([F, W])
        asked = apply_kernel(state, UseAttack(0, 1))
        self.assertEqual(the_record(self, state, asked)[0], (0, 0, 2, 1, 1))
        done = finish(asked)
        self.assertEqual(len(new_events(asked, done, "recover_energy")[0]["cards"]), 1)
        audited(self, done)

    def test_lucky_egg_returns_what_the_hand_has(self):
        state = egg([H.POTION])
        asked = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(the_record(self, state, asked)[0], (0, 0, 2, 1, 1))
        done = finish(asked)
        self.assertEqual(kinds(asked, done)[:2], ["hand_to_deck", "shuffle"])
        audited(self, done)

    def test_lucky_egg_with_an_empty_hand_does_nothing(self):
        state = egg([])
        done = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(the_record(self, state, done)[0], (0, 0, 2, 0, 0))
        events = kinds(state, done)
        self.assertEqual(events[events.index("convention_applied") + 1], "turn_end")  # もどすカードがないので、山札を切らずにワザが終わる
        self.assertIsNone(done.decision)
        audited(self, done)

    def test_surprise_with_an_empty_hand_does_nothing(self):
        state = surprise([])
        done = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(the_record(self, state, done)[0], (0, 1, 1, 0, 0))
        events = kinds(state, done)
        self.assertEqual(events[events.index("convention_applied") + 1], "turn_end")  # 見るカードがないので、山札を切らずにワザが終わる
        audited(self, done)

    def test_trick_reveals_what_the_deck_has_instead_of_halting(self):
        state = trick([G] + [H.RATTATA] * 3)
        asked = apply_kernel(state, UseAttack(0, 0))
        searching = answer(asked, asked.decision.options[:2])
        self.assertEqual(the_record(self, asked, searching, DECK)[0], (0, 0, 2, 1, 1))
        self.assertIsNot(searching.phase, Phase.HALTED)
        self.assertEqual((searching.decision.kind, searching.decision.min_choices, searching.decision.max_choices), ("search_deck", 1, 1))
        done = finish(searching)
        self.assertEqual(kinds(searching, done)[:2], ["reveal_from_deck", "shuffle"])
        audited(self, done)
        rejects(self, asked, ResolveDecision(0, asked.decision.id, ()), GS1)  # 範囲の外: 0 枚の答えは今までどおり

    def test_bubble_jump_moves_the_single_card(self):
        state = bubble()
        done = finish(apply_kernel(state, UseAttack(0, 1)))
        self.assertEqual(the_record(self, state, done)[0], (0, 0, 2, 1, 1))
        events = kinds(state, done)
        at = events.index("convention_applied")
        self.assertEqual(events[at + 1:at + 3], ["attack_attach_energy", "return_in_play_to_hand"])  # つけ替えたので、手札にもどる
        audited(self, done)

    def test_attract_current_attaches_what_the_deck_has(self):
        state = attract([LT, W, W, W])
        asked = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual((asked.decision.kind, asked.decision.min_choices, asked.decision.max_choices, len(asked.decision.options)), ("attach_from_deck", 1, 1, 1))
        done = finish(asked)
        self.assertEqual(the_record(self, asked, done, DECK)[0], (0, 0, 3, 1, 1))
        self.assertEqual(kinds(asked, done)[:3], ["convention_applied", "attach_energy_from_deck", "shuffle"])
        audited(self, done)

    def test_belly_drum_attaches_what_the_deck_has(self):
        state = belly([G] + [H.RATTATA] * 3)
        asked = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual((asked.decision.min_choices, asked.decision.max_choices, len(asked.decision.options)), (1, 1, 1))
        done = finish(asked)
        self.assertEqual(the_record(self, asked, done, DECK)[0], (0, 0, 2, 1, 1))
        self.assertEqual(kinds(asked, done)[:3], ["convention_applied", "attach_energy_from_deck", "shuffle"])
        audited(self, done)

    def test_deck_searches_do_not_depend_on_the_deck_before_declaring(self):
        """山札の中身で決まる場面は、宣言の前に断らない（足りる山札でも足りない山札でも、同じに受け付ける）。"""
        for deck in ([G] * 7 + [H.RATTATA] * 3, [G] + [H.RATTATA] * 3, [H.RATTATA] * 4):
            with self.subTest(deck=len(deck)):
                self.assertIsNotNone(apply_kernel(belly(deck), UseAttack(0, 0)).decision)


class ApiTest(unittest.TestCase):
    """対戦の入口（HostedGame）と候補 API: TR10 では受理できる候補、厳密側では実行できない候補。同じ盤面から、候補 API の送信と直接のコマンドは同じ状態になる。"""

    def candidate(self, state):
        host = L.ActionHost(A.HostedGame(state.clone()))
        session = host.session(0)
        r = session.candidates()
        return host, session, r, next(c for c in r["candidates"] if c["kind"] == L.KIND_PLAY_TRAINER)

    def test_candidate_and_direct_command_agree(self):
        state = maintenance([W])  # ほかの手札は水エネルギー 1 枚（使えるトレーナーはメンテナンスだけ）
        host, session, r, cand = self.candidate(state)
        before = snap(host.game.state)
        (option,) = session.inputs(r["game"], r["revision"], cand["id"])["stages"][0]["options"]
        self.assertTrue(option["eligible"])
        self.assertTrue(session.check(r["game"], r["revision"], cand["id"], [option["id"]])["valid"])
        self.assertEqual(snap(host.game.state), before)  # 候補・入力・check までで状態・乱数・ログは変わらない
        self.assertEqual(session.submit(r["game"], r["revision"], cand["id"], [option["id"]]).outcome, D.ACCEPTED)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(play_first(state), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(host.game.state), snap(game.state))

    def test_strict_candidate_is_not_executable(self):
        host, session, r, cand = self.candidate(maintenance([W], C.DEFAULT_SET))
        (option,) = session.inputs(r["game"], r["revision"], cand["id"])["stages"][0]["options"]
        self.assertEqual((cand["processability"], cand["reasons"]), (L.RULING_UNRESOLVED, [L.REASON_STOPS]))
        self.assertEqual((option["eligible"], option["processability"]), (False, L.RULING_UNRESOLVED))
        self.assertEqual(session.submit(r["game"], r["revision"], cand["id"], [option["id"]]).refusal.code, L.CANDIDATE_NOT_EXECUTABLE)


class SnapshotTest(unittest.TestCase):
    def test_restore_keeps_the_set_and_the_result(self):
        state = maintenance([H.POTION])
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR10))
        self.assertEqual(snap(finish(play(report.state))), snap(finish(play(state))))
        asked = play(state)  # 規約の記録のあと、決定を待っている状態
        again = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
        self.assertEqual(snap(again.state), snap(asked))
        self.assertEqual(snap(finish(again.state)), snap(finish(asked)))


class AuditTest(unittest.TestCase):
    """ログの監査（s2a_problems）は規約の記録を、監査が独立に持つ表とログの並びで照らす。"""

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = finish(play(maintenance([H.POTION])))
        self.assertEqual(s2a_problems(done), [])
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        for label, change in (("extra_field", lambda e: e.update(hand=1)), ("wrong_owner", lambda e: e.update(target_owner=1)),
                              ("wrong_user", lambda e: e.update(player=1)), ("wrong_source", lambda e: e.update(source="PMCG1-088")),
                              ("more_processed", lambda e: e.update(processed=2)), ("not_short", lambda e: e.update(required=1)),
                              ("wrong_available", lambda e: e.update(available=0, processed=0)), ("wrong_scene", lambda e: e.update(scene=FC1)),
                              ("attack_source_without_attack", lambda e: e.update(source="PMCG6-075#0"))):
            with self.subTest(label):
                bad = done.clone()
                record = dict(bad.log[i])
                change(record)
                log = list(bad.log)
                log[i] = record
                bad.log = type(bad.log)(log)
                self.assertNotEqual(s2a_problems(bad), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = finish(play(maintenance([H.POTION])))
        done.conventions = C.registered_identity(TR9)
        self.assertNotEqual(s2a_problems(done), [])  # TR9 の集合の対戦に、この規約の記録があってはならない

    def test_record_is_public_and_holds_no_card(self):
        """規約の記録は全員に同じに見え、カードの uid を書かない（数とプレイヤーと発生元だけ）。山札の中身で決まる場面も、見せるカードの数と同じ数だけ。"""
        from kyuura_engine.observation import visible_log

        for state in (maintenance([H.POTION]), ark([W, H.RATTATA])):
            done = finish(play(state))
            records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
            self.assertEqual(records[0], records[1])
            self.assertEqual(records[0], records[2])
            self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"},
                             {"player", "target_owner", "source", "required", "available", "processed"})
        shown = [e for e in visible_log(done, 1) if e["kind"] == "reveal_from_deck"]
        self.assertEqual(len(shown), records[0][0]["processed"])  # 相手に見せたカードの数 = 記録の処理する数


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr10-v0.257.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr10-v0.257.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR10[0], 1, C.PINNED_SET_DIGESTS[TR10], len(C.SETS[TR10].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(set(data["convention"]["record_fields"]), set(convention.content["record"]))
        self.assertEqual(data["convention"]["illegal_code_when_none"], E.STATED_NONE_CODE)
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual(data["decision"]["implemented_in_this_version"], ["D9"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR10@1", PUBLIC, DECK, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも", NONE_CODE,
                     "行っていません", "実装の読み方", *(t["card"] for t in data["trainers"]), *(a["element"].split("(")[0] for a in data["attack_elements"])):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr10-v0.257.md", (ROOT / path).read_text(encoding="utf-8"), path)

    def test_document_lists_the_registered_cards_and_elements(self):
        """文書のトレーナーは登録の効果の型と同じ。ワザは登録にあり、要素の名前は解決の基盤（programs.py）にある（カード ID で決めていない）。"""
        from kyuura_engine.resolution import programs as P

        data = json.loads((ROOT / "docs" / "play-convention-tr10-v0.257.json").read_text(encoding="utf-8"))
        registry = E.DEFAULT_EFFECTS
        for trainer in data["trainers"]:
            self.assertEqual(type(registry.trainer_entry(trainer["card"]).effect).__name__, trainer["effect"], trainer["card"])
        self.assertEqual(sorted(t["card"] for t in data["trainers"] if t["none"] == "unusable"),
                         sorted(data["decision"]["zero_targets"]["decided_by_user"] + data["decision"]["zero_targets"]["applied_by_implementation_reading"]))
        keys = {str(key) for key in registry.attack_keys()}
        for element in data["attack_elements"]:
            self.assertIn(element["attack"], keys)
            self.assertTrue(hasattr(P, element["element"].split("(")[0]), element["element"])
        self.assertEqual((len(data["trainers"]), len(data["attack_elements"])), (8, 9))


if __name__ == "__main__":
    unittest.main()
