"""v0.258（docs/play-convention-tr11-v0.258.md）: 「最大 N」「好きなだけ」の決定で、選べるものがあっても 0 を選べるプレイ用の続行規約
PC-UP-TO-ZERO-CHOICE@1（開発用の集合 CS-KYUURA-PLAY-TR11@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1。範囲は族 PF-UP-TO-ZERO の全部。この版は、特殊能力の PW3 を除く 10 の停止コード）。
明示的に選んだ TR11 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。既存の版のテストの盤面を使う。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・停止コードごとの照会）
- 厳密側（既定の集合と TR10）は、23 の場面とも今のまま止まる（決定は待ったまま。状態・ログ・乱数は変わらない）
- TR11 の受理: 規約の記録のあと、0 のまま、そのあとの処理（山札を切る・コイン・次の決定・ワザの続き）
- 選べるものが公開の情報で 0 のトレーナー 3 枚は、規約による不正な操作（カードは手札のまま）
- 1 以上の答えは、TR11 でも既定の集合と同じログ
- 範囲の外（特殊能力の PW3・採用済みの ER9・H4 の規約）は変わらない
- 保存と復元・候補 API と直接のコマンド・ログの監査（改ざんの検出）
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.engine import check_invariants, new_game
from kyuura_engine.errors import IllegalActionError, UnsupportedError
from kyuura_engine.observation import HIDDEN_COUNT_KINDS
from kyuura_engine.serialize import FORMAT_VERSIONS, state_to_dict
from tests import helpers as H
from tests import test_continuous_powers_v0_46 as S46
from tests import test_deck_search_stop_oracles_v0_151 as S151
from tests import test_fossil_basic_virtual_attacks_v0_120 as S120
from tests import test_fossil_hidden_info_v0_47 as S47
from tests import test_held_cards_v0_31_stops as S31
from tests import test_hidden_card_trainers_v0_63 as S63
from tests import test_light_powers_evolution_v0_84 as S84
from tests import test_neo_trainer_components_v0_80 as S80
from tests import test_play_convention_tr10_v0_257 as T10
from tests import test_power_decisions_v0_42 as S42
from tests import test_search_energy_pokemon_v0_75 as S75
from tests import test_selfdestruct_spread_count_v0_39 as S39
from tests import test_shining_gentle_v0_83 as S83
from tests import test_spread_damage_allocation_v0_115 as S115
from tests import test_unbounded_coins_heal_allocation_v0_118 as S118
from tests import test_variable_coins_search_attachments_v0_113 as S113
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
LATEST = max(FORMAT_VERSIONS)
TR11 = ("CS-KYUURA-PLAY-TR11", 1)
TR10 = ("CS-KYUURA-PLAY-TR10", 1)
CONV_ID = "PC-UP-TO-ZERO-CHOICE"
NONE_CODE = "NO_CARDS_FOR_UP_TO_CHOICE"
STRICT_SETS = (C.DEFAULT_SET, TR10)
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W, F, G = H.WATER, H.FIRE, H.GRASS
GS1, HC5, HC7 = "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE", "UNRESOLVED_DISCARD_ANY_NUMBER_ZERO", "UNRESOLVED_ATTACH_FROM_DISCARD_ZERO"
RKB1, HZ1, NG1 = "UNRESOLVED_DISCARD_UP_TO_ZERO", "UNRESOLVED_HEAL_UP_TO_ZERO", "UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE"
PD2, RT1, SR2 = "UNRESOLVED_POKEDEX_UP_TO_ZERO", "UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE", "UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE"
UPZ1 = "UNRESOLVED_TRAINER_UP_TO_ZERO_CHOICE"
CODES = (GS1, HC5, HC7, RKB1, HZ1, NG1, PD2, RT1, SR2, UPZ1)
PW3, ER9, H4 = "UNRESOLVED_POWER_ZERO_CARDS", "UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE", "UNRESOLVED_RECOVER_ZERO_ENERGY"
GARBAGE_RUN, GAMBLE, POKEDEX_REPRINT, ROCKETS_TRAP, SUPER_RETRIEVAL, CHARGE, AMPLIFIER = (
    "PMCG4-057", "GD5-015", "GD1-022", "PMCG5-096", "PR1-009", "neo1-087", "neo4-102")
EXISTING_SET_DIGESTS = {**T10.EXISTING_SET_DIGESTS, TR10: "sha256:ee8c2e77ca5e1f03a26b39af0dec36443cf6e127e1fe1ff0afd7b6287510a549"}


def under(state, key=TR11):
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


def answer(state, choices, *coins):
    if coins:
        state = with_coin_results(state, *coins)
    d = state.decision
    return apply_kernel(state, ResolveDecision(d.player, d.id, tuple(choices)))


def attack(state, index, *coins):
    return apply_kernel(with_coin_results(state, *coins) if coins else state, UseAttack(0, index))


def new_kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


# ---------------------------------------------------------------- 盤面（0 を答えられる決定を待っている状態を返す）


def garbage_run(key):
    return S80.use(under(S80.board([GARBAGE_RUN], discard=[H.POTION, W]), key), GARBAGE_RUN)


def gamble(key):
    return S80.use(under(S80.board([GAMBLE, W]), key), GAMBLE)


def pokedex(key):
    return S80.use(under(S80.board([POKEDEX_REPRINT], deck=[W, F, G]), key), POKEDEX_REPRINT)


def rockets_trap(key):
    return S80.use(under(S80.board([ROCKETS_TRAP], opponent_hand=[H.POTION, W]), key), ROCKETS_TRAP, coins=(HD,))


def super_retrieval(key):
    state = S80.use(under(S80.board([SUPER_RETRIEVAL, W, F], discard=[W]), key), SUPER_RETRIEVAL)
    return answer(state, state.decision.options[:2])


def charge(key):
    return S80.use(under(S80.board([CHARGE], discard=[W]), key), CHARGE, coins=(HD,))


def amplifier(key):
    state = S80.use(under(S80.board([AMPLIFIER, G], deck=[W, H.RATTATA]), key), AMPLIFIER)
    return S80.answer_with_first_coin(state, state.decision.options, HD)  # もどした草エネルギーも選べる（選べるのは 2 枚）


def challenge(key):
    return S63.answer(S63.use(under(S63.challenge_board(), key), S63.CHALLENGE), (1,))


def breeder(key):
    return S84.play(under(S84.BreederCoupleTest().two_machop([W, H.LIGHT_MACHOKE, W]), key), H.BREEDER_COUPLE)


def wildfire(key):
    return attack(under(S31.board(S31.mon(S31.MOLTRES, (F, F))), key), 0)


def absorption(key):
    return attack(under(S75.board([], active=S75.m(S75.MEWTWO_PR1, (H.PSYCHIC,)), discard=[F, H.POTION]), key), 0)


def crabhammer_call(key):
    return attack(under(S75.board([], active=S75.m(S75.KINGLER_ES3, (W,)), deck=[W, F, W, W, W]), key), 0, HD)


def spore(key):
    return attack(under(S120.table(S120.spec(S120.JUMPLUFF, (G,), below=(S120.HOPPIP, S120.SKIPLOOM)),
                                   bench=(S120.HOPPIP, S120.spec(S120.SKIPLOOM, below=(S120.HOPPIP,))), deck=[S120.SKIPLOOM, S120.JUMPLUFF, W]), key), 0)


def gigaspark(key):
    return attack(under(S39.board(S39.mon(S39.FOSSIL_RAICHU), None, opponent_bench=(H.RATTATA, H.PIKACHU)), key), 0)


def bench_targets(key):
    return S115.attack(under(S115.board(S115.mon(S115.BROCKS_ONIX, (S115.F,) * 3), opponent_bench=(H.RATTATA, H.PIKACHU, H.MACHOP)), key), 1)


def rock_blast(key):
    return S115.attack(under(S115.board(S115.mon(S115.GOLEM_PR1, (S115.F,) * 3), opponent=S115.mon(H.CHANSEY)), key), 1)


def good_deed(key):
    state = attack(under(S42.board(S42.mon(S42.SABRINAS_JYNX), S42.mon(S42.HITMONCHAN, (F, F), damage=30), deck=(G, W, F)), key), 0)
    return answer(state, (state.players[1].active.pokemon_id,))


def fairy_miracle(key):
    return attack(under(S42.board(S42.mon(S42.ERIKAS_CLEFABLE), bench=(S42.mon(S42.RATTATA, (F,), damage=10),)), key), 0, HD)


def sunlight(key):
    state = attack(under(S83.board(S83.mon(H.LIGHT_SUNFLORA, (W, W), evolved_from=S83.SUNKERN), hand=(G, G, G, W), bench=(H.TANGELA, H.RATTATA)), key), 0)
    return answer(state, (state.players[0].bench[0].pokemon_id,))


def fire_rush(key):
    return attack(under(S113.board(S113.mon(S113.DARK_TYPHLOSION, (F,)), opponent=S113.mon(S113.CHANSEY)), key), 1)


def aroma(key):
    return attack(under(S118.WonderAromaTest().aroma(), key), 0, HD, TL)


def prophecy(key):
    return answer(attack(under(S47.board(S47.mon(S47.HYPNO, (S47.P,)), opponent_deck=[W, F, S47.P, S47.L, S47.BILL]), key), 0), (1,))


def growth(key):
    return attack(under(S46.board(S46.mon(S46.ERIKAS_VENUSAUR, (G,)), hand=(G,)), key), 0, HD)


def trick(key):
    return attack(under(S151.trick([W, F, W]), key), 0)


def zero_row(state):
    return (state.decision.context_value("table").index((0, 0)),)


# (名前, 停止コード, 盤面, 0 の答え, 答えのときのコイン, 選べたものの数, 記録のすぐあとの出来事（ワザは番の終わりの前まで）)
CASES = (
    ("garbage_run", NG1, garbage_run, (), (), 1, ["trainer_take_none", "shuffle", "discard_trainer"]),
    ("gamble", HC5, gamble, (), (HD,), 1, ["trainer_discard_declined", "coin_flip", "discard_trainer"]),
    ("pokedex", PD2, pokedex, (0,), (), 3, ["look_at_deck_top_declined", "discard_trainer"]),
    ("rockets_trap", RT1, rockets_trap, (), (), 2, ["shuffle", "discard_trainer"]),
    ("super_retrieval", SR2, super_retrieval, (), (), 1, ["discard_trainer"]),
    ("charge", UPZ1, charge, (), (), 1, ["shuffle", "discard_trainer"]),
    ("amplifier", UPZ1, amplifier, (), (), 2, ["shuffle", "discard_trainer"]),
    ("challenge", HC5, challenge, (), (), 2, []),
    ("breeder", UPZ1, breeder, (), (), 2, ["shuffle", "discard_trainer"]),
    ("wildfire", HC5, wildfire, (), (), 2, []),
    ("absorption", HC7, absorption, (), (), 1, []),
    ("crabhammer_call", HC7, crabhammer_call, (), (), 4, ["attach_energy_from_deck_none"]),
    ("spore", HC5, spore, (), (), 2, ["shuffle"]),
    ("gigaspark", GS1, gigaspark, (), (), 2, []),
    ("bench_targets", GS1, bench_targets, (), (), 3, []),
    ("rock_blast", RKB1, rock_blast, (), (), 3, ["discard_energy_declined"]),
    ("good_deed", HC5, good_deed, (0,), (), 3, []),
    ("fairy_miracle", HC5, fairy_miracle, (), (), 2, []),
    ("sunlight", HC7, sunlight, (), (), 3, []),
    ("fire_rush", HC5, fire_rush, (), (), 1, ["discard_energy_declined"]),
    ("aroma", HZ1, aroma, zero_row, (), None, []),
    ("prophecy", GS1, prophecy, (0,), (), 3, []),
    ("growth", HC7, growth, (), (), 1, []),
    ("trick", GS1, trick, (), (), 2, ["shuffle"]),
)
# 選べるものが公開の情報で 0 のトレーナー（名前, 停止コード, カード, 盤面の引数）
NONE_CASES = (
    ("garbage_run", NG1, GARBAGE_RUN, {"discard": []}),
    ("gamble", HC5, GAMBLE, {}),
    ("rockets_trap", RT1, ROCKETS_TRAP, {"opponent_hand": []}),
)


def zero_of(case, state):
    return case[3](state) if callable(case[3]) else case[3]


class RegistrationTest(unittest.TestCase):
    def test_tr11_set_members_and_digests(self):
        spec = C.SETS[TR11]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr10 = C.SETS[TR10]
        self.assertEqual(len(tr10.members), 29)
        self.assertEqual(spec.members, tr10.members + ((CONV_ID, 1),))  # TR10@1 の 29 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR11])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(sorted(convention.scenes), sorted(CODES))
        self.assertEqual(convention.content["record"], ["player", "available"])
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        for code in CODES:  # どの停止コードも、続行規約はこの 1 つだけ
            self.assertEqual([key for key, c in C.CONVENTIONS.items() if code in c.scenes], [(CONV_ID, 1), ("PC-UP-TO-ZERO-CHOICE-ANY-USE", 1)], code)  # v0.564: 場面をすべて持つ規約（TR162。同じ集合には入れない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr11(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1), ("CS-KYUURA-PLAY-TR4", 1), ("CS-KYUURA-PLAY-TR9", 1)):
            state = under(S80.board([GARBAGE_RUN]), key)
            for code in CODES:
                self.assertIsNone(E.zero_choice_continuation(state, code), (key, code))
        state = under(S80.board([GARBAGE_RUN]))
        for code in CODES:
            lookup = E.zero_choice_continuation(state, code)
            self.assertEqual((lookup.convention, lookup.scene, lookup.code), ((CONV_ID, 1), code, code))
        self.assertIsNone(E.zero_choice_continuation(state, PW3))  # 特殊能力の 0 枚は、この規約の範囲の外
        # 採用済みの 2 つの規約（エネルギー回収・エナジーへんかん）は、今までの規約のまま
        self.assertEqual(C.continuation_for(state, ER9).convention, ("PC-ENERGY-RETRIEVAL-ZERO", 1))
        self.assertNotEqual(C.continuation_for(state, H4).convention, (CONV_ID, 1))

    def test_new_game_only_when_selected(self):
        deck = H.expand_decklist({H.DRATINI: 4, H.LIGHTNING: 56})
        self.assertEqual(new_game(deck, deck, 1).conventions.key, C.DEFAULT_SET)
        self.assertEqual(new_game(deck, deck, 1, conventions="CS-KYUURA-PLAY-TR11@1").conventions, C.registered_identity(TR11))

    def test_engine_does_not_branch_on_the_convention_name(self):
        """エンジンの処理は停止コードで照会する（規約の ID で分岐しない）。規約の ID が出るのは登録（conventions.py）だけ。"""
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_zero_answers_still_stop(self):
        for key in STRICT_SETS:
            for case in CASES:
                name, code, build = case[:3]
                with self.subTest(key=key, case=name):
                    waiting = build(key)
                    before = snap(waiting)
                    with self.assertRaises(UnsupportedError) as raised:
                        answer(waiting, zero_of(case, waiting), *case[4])
                    self.assertEqual(raised.exception.code, code)
                    self.assertEqual(snap(waiting), before)  # 決定は待ったまま。状態・ログ・乱数は変わらない

    def test_trainers_without_anything_to_choose_still_stop(self):
        for key in STRICT_SETS:
            for name, code, card, board in NONE_CASES:
                with self.subTest(key=key, case=name):
                    state = under(S80.board([card], **board), key)
                    before = snap(state)
                    with self.assertRaises(UnsupportedError) as raised:
                        S80.use(state, card)
                    self.assertEqual(raised.exception.code, code)
                    self.assertEqual(snap(state), before)


class AcceptTest(unittest.TestCase):
    def test_zero_is_recorded_and_the_rest_proceeds(self):
        for case in CASES:
            name, code, build, _, coins, available, following = case
            with self.subTest(case=name):
                waiting = build(TR11)
                self.assertEqual(check_invariants(waiting), [])
                decided_by = waiting.decision.player
                done = answer(waiting, zero_of(case, waiting), *coins)
                events = done.log[len(waiting.log):]
                record = events[0]
                self.assertEqual((record["kind"], record["convention"], record["version"], record["scene"], record["code"], record["player"]),
                                 ("convention_applied", CONV_ID, 1, code, code, decided_by))
                # v0.259: 選べるものの数を決めるプレイヤーだけが見る決定（山札・手札から選ぶ）の記録には、選べたものの数を書かない
                hidden = waiting.decision.kind in HIDDEN_COUNT_KINDS
                self.assertEqual("available" in record, not hidden, name)
                if available is not None and not hidden:
                    self.assertEqual(record["available"], available)
                self.assertEqual([e["kind"] for e in events[1:1 + len(following)]], following)
                self.assertEqual(len([e for e in done.log if e["kind"] == "convention_applied"]), 1)
                audited(self, done)

    def test_zero_moves_no_card(self):
        """0 を選んだら、選ぶ内容では何も動かない（手札・トラッシュ・場のエネルギー・ダメージ・ベンチ）。動くのは、説明のそのあとの処理だけ。"""
        for case in CASES:
            name = case[0]
            if name in ("gamble", "challenge"):  # コインのあとの処理・次のプレイヤーの決定は別に確かめる
                continue
            with self.subTest(case=name):
                waiting = case[2](TR11)
                done = answer(waiting, zero_of(case, waiting), *case[4])
                for player in (0, 1):
                    before, after = ([(x.card, tuple(x.energy), x.damage) for x in state.players[player].in_play()] for state in (waiting, done))
                    self.assertEqual(before, after)
                moved = {"discard_energy", "attach_energy_from_discard", "attach_energy_from_deck", "attach_energy_from_hand", "discard_from_hand", "retrieve_energy",
                         "retrieve_trainer", "hand_to_deck", "attack_heal", "look_at_deck_top", "evolve", "return_to_hand", "reveal_from_deck", "bench_from_deck"}
                self.assertFalse(moved & set(new_kinds(waiting, done)))

    def test_gamble_flips_the_coin_and_draws_nothing(self):
        waiting = gamble(TR11)
        for side in (HD, TL):
            done = answer(waiting, (), side)
            self.assertEqual(new_kinds(waiting, done), ["convention_applied", "trainer_discard_declined", "coin_flip", "discard_trainer"])
            self.assertEqual(len(done.players[0].hand), len(waiting.players[0].hand))  # 0 枚をトラッシュして、0 枚を引く
            audited(self, done)

    def test_challenge_goes_on_to_the_opponent(self):
        waiting = challenge(TR11)
        asked = answer(waiting, ())
        self.assertEqual((asked.decision.kind, asked.decision.player), (waiting.decision.kind, 1))  # 自分は 0 枚。次は相手が選ぶ
        done = answer(asked, ())
        self.assertIsNone(done.decision)
        self.assertEqual([(e["code"], e["player"]) for e in done.log if e["kind"] == "convention_applied"], [(HC5, 0), (HC5, 1)])
        self.assertEqual([e["player"] for e in done.log[len(waiting.log):] if e["kind"] == "shuffle"], [0, 1])  # 出したカードはなく、それぞれの山札を切る
        self.assertEqual([len(p.bench) for p in done.players], [len(p.bench) for p in waiting.players])
        audited(self, done)

    def test_positive_answers_are_the_same_as_the_default_set(self):
        for name, build, choose, coins in (("garbage_run", garbage_run, lambda s: s.decision.options[:1], ()),
                                          ("gigaspark", gigaspark, lambda s: s.decision.options[:1], ()),
                                          ("good_deed", good_deed, lambda s: (1,), ()),
                                          ("pokedex", pokedex, lambda s: (1,), ()),
                                          ("wildfire", wildfire, lambda s: s.decision.options[:1], ())):
            with self.subTest(case=name):
                logs = []
                for key in (TR11, C.DEFAULT_SET):
                    waiting = build(key)
                    done = answer(waiting, choose(waiting), *coins)
                    self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
                    logs.append([dict(e) for e in done.log])
                    audited(self, done)
                self.assertEqual(logs[0], logs[1])

    def test_decisions_do_not_mark_zero_as_stopping(self):
        """答えのときに止める選択（unresolved_choices）で 0 を止めていた 3 つの決定は、TR11 では 0 を止める選択にしない（厳密側は今までどおり）。"""
        for name, build in (("pokedex", pokedex), ("good_deed", good_deed), ("aroma", aroma)):
            with self.subTest(case=name):
                self.assertEqual(tuple(build(TR11).decision.context_value("unresolved_choices", ())), ())
                self.assertNotEqual(tuple(build(C.DEFAULT_SET).decision.context_value("unresolved_choices", ())), ())


class NoneTest(unittest.TestCase):
    def test_trainers_without_anything_to_choose_cannot_be_played(self):
        for name, _, card, board in NONE_CASES:
            with self.subTest(case=name):
                state = under(S80.board([card], **board))
                before = snap(state)
                with self.assertRaises(IllegalActionError) as raised:
                    S80.use(state, card)
                self.assertEqual(raised.exception.code, NONE_CODE)
                self.assertEqual(snap(state), before)  # カードは手札のまま。記録も書かない


class ScopeTest(unittest.TestCase):
    def test_power_zero_cards_still_stop(self):
        """特殊能力の 0 枚（PW3）は、この規約の範囲の外（TR11 でも今までどおり止まる）。v0.259 の別の規約（PC-POWER-ZERO-CARDS。TR12 の集合）が扱う。"""
        self.assertNotIn(PW3, C.CONVENTIONS[(CONV_ID, 1)].scenes)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if PW3 in c.scenes], [("PC-POWER-ZERO-CARDS", 1)])
        self.assertNotIn(("PC-POWER-ZERO-CARDS", 1), C.SETS[TR11].members)
        self.assertIsNone(C.continuation_for(under(S80.board([GARBAGE_RUN])), PW3))


class ApiTest(unittest.TestCase):
    """対戦の入口（HostedGame）: TR11 では 0 の答えを受け付け、厳密側では止まる（決定は待ったまま）。直接のコマンドと同じ状態になる。"""

    def test_hosted_game_accepts_zero_only_in_tr11(self):
        waiting = garbage_run(TR11)
        game = A.HostedGame(waiting.clone())
        d = waiting.decision
        self.assertEqual(game.submit(ResolveDecision(d.player, d.id, ()), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(answer(waiting, ())))
        strict = garbage_run(C.DEFAULT_SET)
        game = A.HostedGame(strict.clone())
        d = strict.decision
        before = snap(game.state)
        self.assertNotEqual(game.submit(ResolveDecision(d.player, d.id, ()), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_candidates_do_not_change_the_state(self):
        waiting = garbage_run(TR11)
        host = L.ActionHost(A.HostedGame(waiting.clone()))
        before = snap(host.game.state)
        result = host.session(0).candidates()
        self.assertTrue(result["candidates"])
        self.assertEqual(snap(host.game.state), before)


class SnapshotTest(unittest.TestCase):
    def test_restore_keeps_the_set_and_the_result(self):
        for build in (garbage_run, good_deed):
            waiting = build(TR11)
            report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(waiting)))
            self.assertEqual(report.status, "restored")
            self.assertEqual(report.state.conventions, C.registered_identity(TR11))
            zero = (0,) if build is good_deed else ()
            self.assertEqual(snap(answer(report.state, zero)), snap(answer(waiting, zero)))


class AuditTest(unittest.TestCase):
    """ログの監査（s2a_problems）は規約の記録を、監査が独立に持つ表とログの並びで照らす。"""

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = answer(garbage_run(TR11), ())
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("extra_field", lambda log, i: log[i].update(source="PMCG4-057")), ("missing_player", lambda log, i: log[i].pop("player")),
                              ("wrong_player", lambda log, i: log[i].update(player=2)), ("negative", lambda log, i: log[i].update(available=-1)),
                              ("not_a_number", lambda log, i: log[i].update(available=True)), ("wrong_scene", lambda log, i: log[i].update(scene=PW3)),
                              ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("processed_after_zero", lambda log, i: log.insert(i + 1, {"kind": "retrieve_trainer", "turn": log[i]["turn"], "player": 0, "card": 1}))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = answer(garbage_run(TR11), ())
        done.conventions = C.registered_identity(TR10)
        self.assertNotEqual(s2a_problems(done), [])  # TR10 の集合の対戦に、この規約の記録があってはならない

    def test_hidden_counts_are_not_written(self):
        """v0.259: 山札・手札から選ぶ決定（選べるものの数は決めるプレイヤーだけが見る）で 0 を選んだ記録は、選べたものの数を書かない（全員に同じに見える）。"""
        from kyuura_engine.observation import visible_log

        for build, coins in ((gamble, (HD,)), (crabhammer_call, ()), (growth, ()), (sunlight, ())):
            waiting = build(TR11)
            self.assertIn(waiting.decision.kind, HIDDEN_COUNT_KINDS)
            done = answer(waiting, (), *coins)
            for viewer in (0, 1, None):
                (record,) = [e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"]
                self.assertEqual(set(record) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player"})
            audited(self, done)

    def test_record_is_public_and_holds_no_card(self):
        """規約の記録は全員に同じに見え、カードの uid を書かない（決めたプレイヤーと、選べたものの数だけ）。"""
        from kyuura_engine.observation import visible_log

        for build, zero in ((garbage_run, ()), (good_deed, (0,)), (gigaspark, ())):
            done = answer(build(TR11), zero)
            records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
            self.assertEqual(records[0], records[1])
            self.assertEqual(records[0], records[2])
            self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "available"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr11-v0.258.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr11-v0.258.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR11[0], 1, C.PINNED_SET_DIGESTS[TR11], len(C.SETS[TR11].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["convention"]["illegal_code_when_none"], E.ZERO_CHOICE_NONE_CODE)
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual(data["decision"]["decided_not_yet_implemented"]["D6"]["code"], PW3)
        self.assertEqual((data["tests"]["scenes_covered"], len(data["trainers"]), len(data["attack_elements"])), (len(CASES), 9, 14))
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR11@1", *CODES, *data["convention"]["rulings"].values(), data["convention"]["digest"], data["set"]["digest"],
                     "2026-12-16", "公式の裁定でも", NONE_CODE, "行っていません", "実装の読み方", PW3,
                     *(card for t in data["trainers"] for card in t["cards"]), *(a["element"] for a in data["attack_elements"])):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr11-v0.258.md", (ROOT / path).read_text(encoding="utf-8"), path)

    def test_document_lists_the_registered_cards_and_elements(self):
        """文書のトレーナーは登録の効果の型と同じ。ワザは登録にあり、要素の名前は解決の基盤（programs.py）にある（カード ID で決めていない）。"""
        from kyuura_engine.resolution import programs as P

        data = json.loads((ROOT / "docs" / "play-convention-tr11-v0.258.json").read_text(encoding="utf-8"))
        registry = E.DEFAULT_EFFECTS
        for trainer in data["trainers"]:
            for card in trainer["cards"]:
                self.assertEqual(type(registry.trainer_entry(card).effect).__name__, trainer["effect"], card)
        self.assertEqual(sorted(card for t in data["trainers"] if t.get("none") == "unusable" for card in t["cards"]),
                         sorted(card for _, _, card, _ in NONE_CASES) + ["PMCG6-076"])
        keys = {str(key) for key in registry.attack_keys()}
        for element in data["attack_elements"]:
            self.assertIn(element["attack"], keys)
            self.assertTrue(hasattr(P, element["element"]), element["element"])
            self.assertIn(element["code"], data["convention"]["rulings"].values())


if __name__ == "__main__":
    unittest.main()
