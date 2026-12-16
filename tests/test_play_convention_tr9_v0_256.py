"""v0.256（docs/play-convention-tr9-v0.256.md）: 山札の上から決まった枚数をトラッシュする効果で山札が足りないときのプレイ用の続行規約 PC-DISCARD-DECK-SHORT@1
（開発用の集合 CS-KYUURA-PLAY-TR9@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2「あるだけ処理する」のうち D11）: 山札の枚数が足りないときは、山札にあるだけ
（0 枚をふくむ）をトラッシュして、そのあとの処理を行う。明示的に選んだ TR9 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（HC6 の停止コードは厳密側・
既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。tests.helpers.build_test_state。規約集合は操作の前に置く。コインは with_coin_results）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR8）は 7 か所とも今のまま HC6 で止まる（状態・ログ・乱数は変わらない）
- TR9 の受理: 7 か所それぞれで、規約の記録のすぐあとに、あるだけのトラッシュ。山札 0 枚・N−1 枚・ちょうど N 枚（記録なし）
- トラッシュしたカードを読む処理（手札に加える・つける・ダメージ）は実際にトラッシュしたカードだけ
- 範囲の外の停止（HC5 の 0 枚・ミラクルエネルギー）は TR9 でも同じ
- 保存と復元・候補 API と直接のコマンド・ログの監査（改ざんの検出）
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EvolvePokemon, PlayTrainer, ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.commands import PlayBasicToBench
from kyuura_engine.engine import check_invariants, new_game
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.serialize import FORMAT_VERSIONS, state_to_dict
from tests import helpers as H
from tests import test_entry_energy_evolution_reactions_v0_86 as S86
from tests import test_entry_powers_energy_lifecycle_v0_85 as S85
from tests import test_held_cards_v0_31_stops as S31
from tests import test_search_recovery_trainers_v0_73 as S73
from tests import test_spread_damage_allocation_v0_115 as S115
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import observation_problems, s2a_problems, serialization_problems
from tests.test_held_cards_v0_31 import mon as mon31

ROOT = pathlib.Path(__file__).resolve().parent.parent
LATEST = max(FORMAT_VERSIONS)
TR9 = ("CS-KYUURA-PLAY-TR9", 1)
TR8 = ("CS-KYUURA-PLAY-TR8", 1)
CONV_ID = "PC-DISCARD-DECK-SHORT"
HC6 = "UNRESOLVED_DISCARD_DECK_SHORT"
HC5 = "UNRESOLVED_DISCARD_ANY_NUMBER_ZERO"
MEC1 = "UNRESOLVED_MIRACLE_ENERGY_AS_TYPE"
STRICT_SETS = (C.DEFAULT_SET, TR8)
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W, F = H.WATER, H.FIRE
FERVOR = S73.FERVOR
# 既存の集合の照合値（v0.142〜v0.198 の固定の値。この版で変えない）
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
}


def under(state, key=TR9):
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


def answer(state, choices):
    d = state.decision
    return apply_kernel(state, ResolveDecision(d.player, d.id, tuple(choices)))


def rejects(test, state, command, code=HC6):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as caught:
        apply_kernel(state, command)
    test.assertEqual(caught.exception.code, code)
    test.assertEqual(snap(state), before)  # 状態・ログ・乱数は変わらない


def record_of(test, before, after):
    """新しいログの規約の記録（ちょうど 1 つ）と、そのすぐあとの出来事。"""
    events = new_events(before, after)
    (i,) = [i for i, e in enumerate(events) if e["kind"] == "convention_applied"]
    record = events[i]
    test.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, HC6, HC6))
    return record, events[i + 1]


def counts(record):
    return record["player"], record["target_owner"], record["required"], record["available"], record["processed"]


# ---------------------------------------------------------------- 7 か所の盤面（山札の枚数を引数にする）


def fervor(deck, key=TR9):
    return under(S73.board([FERVOR], deck=deck), key)


def play_fervor(state):
    return apply_kernel(state, PlayTrainer(0, S73.uid_of(state, FERVOR)))


def berserk(deck=None, opponent_deck=None, key=TR9):
    return under(S85.board(S85.croconaw(), hand=(H.FERALIGATR_NEO1,), deck=deck, opponent_deck=opponent_deck), key)


def evolve_command(state):
    return EvolvePokemon(0, state.players[0].hand[0], state.players[0].active.pokemon_id)


def howl(deck, key=TR9, discard=(F,)):
    return under(S86.board(S86.mon(H.RATTATA), bench=(S86.mon(H.CHARMANDER, played_turn=1),), hand=(H.ENTEI_NEO3,), deck=deck, discard=discard), key)


def offer_howl(state):
    return apply_kernel(state, PlayBasicToBench(0, S86.uid(state, H.ENTEI_NEO3)))


def magma(deck, key=TR9):
    """カツラのブーバーの「マグマふんしゅつ」（自分の山札の上から 5 枚。トラッシュした「炎」エネルギーカードの枚数 × 20）。"""
    return under(S31.board(mon31(H.BLAINES_MAGMAR, (F,) * 3), opponent=mon31(H.CHANSEY), deck=deck), key)


def sweep(deck, key=TR9):
    """アリゲイツの「まきこむ」（自分の山札の上から 3 枚）。"""
    return under(S85.board(S85.stage1(H.CROCONAW_PF1, (W,) * 3, base=H.TOTODILE_NEO1), opponent=S85.mon(H.CHANSEY), deck=deck), key)


def wildfire(opponent_deck, key=TR9):
    """ファイヤーの「やまやき」（はがしてすてた枚数を相手の山札の上から）。"""
    return under(S31.board(mon31(H.MOLTRES, (F, F)), opponent=mon31(H.CHANSEY), opponent_deck=opponent_deck), key)


def smash(opponent_deck, key=TR9):
    """わるいバンギラスの「やまくだき」（「おもて」の数を相手の山札の上から）。"""
    return under(S115.board(S115.mon(S115.DARK_TYRANITAR, (S115.F,) * 3), opponent=S115.mon(H.CHANSEY), opponent_deck=opponent_deck), key)


class RegistrationTest(unittest.TestCase):
    def test_tr9_set_members_and_digests(self):
        spec = C.SETS[TR9]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr8 = C.SETS[TR8]
        self.assertEqual(len(tr8.members), 27)
        self.assertEqual(spec.members, tr8.members + ((CONV_ID, 1),))  # TR8@1 の 27 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR9])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval, convention.scenes), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED, (HC6,)))
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual(list(C.scenes_for_code(HC6)), [HC6])  # HC6 は事例に分かれていない
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if HC6 in c.scenes], [(CONV_ID, 1)])
        self.assertTrue({"required", "available", "processed", "target_owner", "source"} <= C.APPLIED_FIELDS)

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr9(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1), (C.PO_SET_ID, 1), ("CS-KYUURA-PLAY-TR3", 1), ("CS-KYUURA-PLAY-TR7", 1)):
            with self.subTest(key=key):
                state = fervor([F] * 5, key)
                self.assertIsNone(C.continuation_for(state, HC6))
                self.assertIsNone(E.deck_short_continuation(state))
        lookup = E.deck_short_continuation(fervor([F] * 5))
        self.assertEqual((lookup.convention, lookup.scene), ((CONV_ID, 1), HC6))

    def test_new_game_only_when_selected(self):
        deck = H.expand_decklist({H.DRATINI: 4, H.LIGHTNING: 56})
        self.assertEqual(new_game(deck, deck, 1).conventions.key, C.DEFAULT_SET)
        self.assertEqual(new_game(deck, deck, 1, conventions="CS-KYUURA-PLAY-TR9@1").conventions, C.registered_identity(TR9))

    def test_engine_does_not_branch_on_the_convention_name(self):
        """エンジンの処理は停止コードの場面で照会する（規約の ID で分岐しない）。規約の ID が出るのは登録（conventions.py）だけ。"""
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    """厳密側（既定の集合）と既存の集合（TR8）は、7 か所とも今のまま HC6 で止まる。"""

    def test_seven_sites_stop_as_before(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                state = fervor([F, W], key)
                rejects(self, state, PlayTrainer(0, S73.uid_of(state, FERVOR)))
                for deck, opponent_deck in (([W] * 4, None), (None, [W] * 4)):
                    state = berserk(deck, opponent_deck, key)
                    rejects(self, state, evolve_command(state))
                offered = offer_howl(howl([F, W, W, W], key))
                self.assertEqual(offered.decision.context_value("unresolved_code"), HC6)
                rejects(self, offered, ResolveDecision(0, offered.decision.id, offered.decision.options))
                rejects(self, magma([F] * 4, key), UseAttack(0, 1))
                rejects(self, sweep([W] * 2, key), UseAttack(0, 1))
                rejects(self, wildfire([], key), UseAttack(0, 0))
                asked = apply_kernel(wildfire([W], key), UseAttack(0, 0))
                rejects(self, asked, ResolveDecision(0, asked.decision.id, tuple(asked.decision.options)))
                rejects(self, with_coin_results(smash([W] * 2, key), HD, HD, HD), UseAttack(0, 0))

    def test_hosted_game_reports_the_unresolved_ruling(self):
        state = fervor([F, W], C.DEFAULT_SET)
        result = A.HostedGame(state.clone()).submit(PlayTrainer(0, S73.uid_of(state, FERVOR)), submitter=0)
        self.assertEqual((result.outcome, result.diagnosis.diagnostic_id), (D.REJECTED, HC6))


class TrainerTest(unittest.TestCase):
    """熱血!: 山札にあるだけをトラッシュし、その中の「炎」エネルギーカードを手札に加える。"""

    def test_short_deck_discards_what_is_there(self):
        state = fervor([F, W])
        done = play_fervor(state)
        record, mill = record_of(self, state, done)
        self.assertEqual(counts(record), (0, 0, 3, 2, 2))
        self.assertEqual(record["source"], FERVOR)
        self.assertEqual((mill["kind"], len(mill["cards"])), ("deck_top_to_discard", 2))
        (returned,) = new_events(state, done, "milled_to_hand")
        self.assertEqual([done.cards[u].card_id for u in returned["cards"]], [F])
        self.assertEqual((len(done.players[0].deck), [done.cards[u].card_id for u in done.players[0].hand]), (0, [F]))
        self.assertIsNone(done.result)  # 山札が 0 枚になっても、カードを引くことではないので負けではない
        audited(self, done)

    def test_empty_deck_discards_nothing(self):
        state = fervor([])
        done = play_fervor(state)
        record, mill = record_of(self, state, done)
        self.assertEqual(counts(record), (0, 0, 3, 0, 0))
        self.assertEqual((mill["kind"], mill["cards"]), ("deck_top_to_discard", ()))
        self.assertEqual(new_events(state, done, "milled_to_hand")[0]["cards"], ())
        self.assertIn(S73.uid_of(state, FERVOR), done.players[0].discard)  # 使い終えてトラッシュ
        audited(self, done)

    def test_exact_count_writes_no_record(self):
        state = fervor([F, W, F])
        done = play_fervor(state)
        self.assertEqual(new_events(state, done, "convention_applied"), [])
        strict = play_fervor(fervor([F, W, F], C.DEFAULT_SET))
        self.assertEqual([dict(e) for e in done.log], [dict(e) for e in strict.log])  # 足りる使用は厳密側と同じ処理


class PowerTest(unittest.TestCase):
    def test_berserk_mills_what_the_chosen_deck_has(self):
        """［あばれんぼう］: 進化させられる。コインで決まった山札にあるだけ。足りる側の山札になったら記録はない。"""
        for side, owner in ((TL, 0), (HD, 1)):
            with self.subTest(side=side):
                state = with_coin_results(berserk([W] * 4, [W] * 3), side)
                done = apply_kernel(state, evolve_command(state))
                record, mill = record_of(self, state, done)
                have = 4 if owner == 0 else 3
                self.assertEqual(counts(record), (0, owner, 5, have, have))
                self.assertEqual((mill["kind"], mill["player"], mill["user"], len(mill["cards"])), ("power_discard_deck", owner, 0, have))
                self.assertEqual(len(done.players[owner].deck), 0)
                self.assertIsNone(done.result)
                audited(self, done)
        state = with_coin_results(berserk([W] * 4, [W] * 6), HD)  # 足りない自分の山札ではなく、足りる相手の山札
        done = apply_kernel(state, evolve_command(state))
        self.assertEqual(new_events(state, done, "convention_applied"), [])
        self.assertEqual(len(new_events(state, done, "power_discard_deck")[0]["cards"]), 5)

    def test_howl_attaches_only_the_discarded_fire(self):
        """［おたけび］: 使える。山札にあるだけをトラッシュし、その中の「炎」エネルギーカードだけをつけて、番を終える。"""
        state = howl([F, W, W])
        offered = offer_howl(state)
        self.assertIsNone(offered.decision.context_value("unresolved_code"))
        first = answer(offered, offered.decision.options)
        record, mill = record_of(self, offered, first)
        self.assertEqual(counts(record), (0, 0, 5, 3, 3))
        self.assertEqual((mill["kind"], len(mill["cards"])), ("deck_top_to_discard", 3))
        self.assertEqual(first.decision.context_value("card"), mill["cards"][0])
        done = answer(first, first.decision.options[:1])
        self.assertEqual(len(new_events(first, done, "power_attach_from_discard")), 1)
        self.assertEqual(done.current_player, 1)
        audited(self, done)

    def test_howl_with_an_empty_deck_still_ends_the_turn(self):
        state = howl([])
        offered = offer_howl(state)
        done = answer(offered, offered.decision.options)
        record, mill = record_of(self, offered, done)
        self.assertEqual(counts(record), (0, 0, 5, 0, 0))
        self.assertEqual(mill["cards"], ())
        self.assertIn("power_turn_end", [e["kind"] for e in new_events(offered, done)])

    def test_howl_miracle_energy_still_stops(self):
        """範囲の外: トラッシュするかもしれないミラクルエネルギーの問い（MEC1）は TR9 でも同じ。"""
        offered = offer_howl(howl([F, H.MIRACLE_ENERGY, W]))
        self.assertEqual(offered.decision.context_value("unresolved_code"), MEC1)


class AttackTest(unittest.TestCase):
    def test_own_deck_attacks(self):
        """マグマふんしゅつ（5 枚）・まきこむ（3 枚）: 自分の山札にあるだけ。ダメージは実際にトラッシュした「炎」エネルギーカードの枚数で決まる。"""
        state = magma([F, W, F, F])
        done = apply_kernel(state, UseAttack(0, 1))
        record, mill = record_of(self, state, done)
        self.assertEqual(counts(record), (0, 0, 5, 4, 4))
        self.assertEqual((mill["kind"], mill["player"], len(mill["cards"])), ("discard_from_deck", 0, 4))
        self.assertEqual(new_events(state, done, "damage")[0]["steps"][0][1], 60)  # 「炎」3 枚 × 20
        audited(self, done)
        empty = magma([])
        nothing = apply_kernel(empty, UseAttack(0, 1))
        record, mill = record_of(self, empty, nothing)
        self.assertEqual((counts(record), mill["cards"]), ((0, 0, 5, 0, 0), ()))
        self.assertEqual([e["amount"] for e in new_events(empty, nothing, "damage")], [0])  # 0 枚 × 20
        state = sweep([W] * 2)
        done = apply_kernel(state, UseAttack(0, 1))
        record, mill = record_of(self, state, done)
        self.assertEqual(counts(record), (0, 0, 3, 2, 2))
        self.assertEqual(len(mill["cards"]), 2)
        audited(self, done)

    def test_exact_count_writes_no_record(self):
        for build, command in ((lambda key: magma([F] * 5, key), UseAttack(0, 1)), (lambda key: sweep([W] * 3, key), UseAttack(0, 1))):
            done = apply_kernel(build(TR9), command)
            self.assertFalse(any(e["kind"] == "convention_applied" for e in done.log))
            self.assertEqual([dict(e) for e in done.log], [dict(e) for e in apply_kernel(build(C.DEFAULT_SET), command).log])

    def test_wildfire_may_discard_more_than_the_opponent_deck(self):
        """やまやき: はがしてすてる枚数を相手の山札の枚数で限らない。相手の山札にあるだけをトラッシュする。相手の山札が 0 枚でも使える。"""
        state = wildfire([W])
        asked = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(asked.decision.max_choices, 2)
        done = answer(asked, asked.decision.options)
        record, mill = record_of(self, asked, done)
        self.assertEqual(counts(record), (0, 1, 2, 1, 1))
        self.assertEqual((mill["kind"], mill["player"], mill["attacker"], len(mill["cards"])), ("discard_from_deck", 1, 0, 1))
        self.assertEqual(len(new_events(asked, done, "discard_energy")), 2)  # 自分のエネルギーカードは 2 枚ともトラッシュする
        one = answer(asked, asked.decision.options[:1])  # 相手の山札の枚数までなら記録はない
        self.assertEqual(new_events(asked, one, "convention_applied"), [])
        empty = wildfire([])
        asked = apply_kernel(empty, UseAttack(0, 0))
        done = answer(asked, asked.decision.options[:1])
        record, mill = record_of(self, asked, done)
        self.assertEqual((counts(record), mill["cards"]), ((0, 1, 1, 0, 0), ()))

    def test_wildfire_zero_choice_still_stops(self):
        """範囲の外: 「好きなだけはがしてすてる」の 0 枚（HC5）は TR9 でも同じ。"""
        asked = apply_kernel(wildfire([W]), UseAttack(0, 0))
        rejects(self, asked, ResolveDecision(0, asked.decision.id, ()), HC5)

    def test_mountain_smash_mills_up_to_the_heads(self):
        """やまくだき: 「おもて」の数が相手の山札より多ければ、あるだけ。少なければ記録はない。ダメージは「おもて」の数のまま。"""
        state = with_coin_results(smash([W] * 2), HD, HD, HD)
        done = apply_kernel(state, UseAttack(0, 0))
        record, mill = record_of(self, state, done)
        self.assertEqual(counts(record), (0, 1, 3, 2, 2))
        self.assertEqual((mill["player"], len(mill["cards"])), (1, 2))
        self.assertEqual(new_events(state, done, "damage")[0]["steps"][0][1], 60)  # 20 × 3（山札の枚数で減らさない）
        audited(self, done)
        fewer = with_coin_results(smash([W] * 2), HD, TL, HD)
        done = apply_kernel(fewer, UseAttack(0, 0))
        self.assertEqual(new_events(fewer, done, "convention_applied"), [])
        self.assertEqual(len(new_events(fewer, done, "discard_from_deck")[0]["cards"]), 2)


class ApiTest(unittest.TestCase):
    """対戦の入口（HostedGame）と候補 API: TR9 では受理・実行できる候補、厳密側では拒否・実行できない候補。同じ盤面から、候補 API の送信と直接のコマンドは同じ状態になる。"""

    def candidate(self, state):
        host = L.ActionHost(A.HostedGame(state.clone()))
        session = host.session(0)
        r = session.candidates()
        return host, session, r, next(c for c in r["candidates"] if c["kind"] == L.KIND_PLAY_TRAINER)

    def test_candidate_and_direct_command_agree(self):
        state = fervor([F, W])
        host, session, r, cand = self.candidate(state)
        before = snap(host.game.state)
        (option,) = session.inputs(r["game"], r["revision"], cand["id"])["stages"][0]["options"]
        self.assertEqual((cand["processability"], option["eligible"], option["processability"]), (L.MAY_STOP_LATER, True, L.MAY_STOP_LATER))
        self.assertTrue(session.check(r["game"], r["revision"], cand["id"], [option["id"]])["valid"])
        self.assertEqual(snap(host.game.state), before)  # 候補・入力・check までで状態・乱数・ログは変わらない
        self.assertEqual(session.submit(r["game"], r["revision"], cand["id"], [option["id"]]).outcome, D.ACCEPTED)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(PlayTrainer(0, S73.uid_of(state, FERVOR)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(host.game.state), snap(game.state))

    def test_strict_candidate_is_not_executable(self):
        host, session, r, cand = self.candidate(fervor([F, W], C.DEFAULT_SET))
        (option,) = session.inputs(r["game"], r["revision"], cand["id"])["stages"][0]["options"]
        self.assertEqual((cand["processability"], cand["reasons"]), (L.RULING_UNRESOLVED, [L.REASON_STOPS]))
        self.assertEqual((option["eligible"], option["processability"]), (False, L.RULING_UNRESOLVED))
        self.assertEqual(session.submit(r["game"], r["revision"], cand["id"], [option["id"]]).refusal.code, L.CANDIDATE_NOT_EXECUTABLE)


class SnapshotTest(unittest.TestCase):
    def test_restore_keeps_the_set_and_the_result(self):
        state = fervor([F, W])
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR9))
        self.assertEqual(snap(play_fervor(report.state)), snap(play_fervor(state)))
        done = play_fervor(state)
        again = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(snap(again.state), snap(done))  # 規約の記録のあるログも同じに復元する


class AuditTest(unittest.TestCase):
    """ログの監査（s2a_problems）は規約の記録を、監査が独立に持つ表とログの並びで照らす。"""

    def test_audit_accepts_the_record_and_detects_tampering(self):
        state = with_coin_results(smash([W] * 2), HD, HD, HD)
        done = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        for label, change in (("extra_field", lambda e: e.update(hand=1)), ("wrong_owner", lambda e: e.update(target_owner=0)),
                              ("wrong_user", lambda e: e.update(player=1)), ("wrong_source", lambda e: e.update(source="PMCG1-001#0")),
                              ("more_processed", lambda e: e.update(processed=3)), ("not_short", lambda e: e.update(required=2)),
                              ("wrong_available", lambda e: e.update(available=1, processed=1))):
            with self.subTest(label):
                bad = done.clone()
                record = dict(bad.log[i])
                change(record)
                log = list(bad.log)
                log[i] = record
                bad.log = type(bad.log)(log)
                self.assertNotEqual(s2a_problems(bad), [])
        moved = done.clone()
        log = list(moved.log)
        log.insert(i + 1, log.pop(i))  # トラッシュのあとに置く
        moved.log = type(moved.log)(log)
        self.assertNotEqual(s2a_problems(moved), [])

    def test_record_is_public_and_holds_no_card(self):
        """規約の記録は全員に同じに見え、カードの uid を書かない（枚数とプレイヤーと発生元だけ）。"""
        from kyuura_engine.observation import visible_log

        state = fervor([F, W])
        done = play_fervor(state)
        records = [[e for e in visible_log(done, viewer)[len(state.log):] if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"},
                         {"player", "target_owner", "source", "required", "available", "processed"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr9-v0.256.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr9-v0.256.json").read_text(encoding="utf-8"))
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]),
                         (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR9[0], 1, C.PINNED_SET_DIGESTS[TR9], len(C.SETS[TR9].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), C.CONVENTIONS[(CONV_ID, 1)].scenes)
        self.assertEqual(set(data["convention"]["record_fields"]), set(C.CONVENTIONS[(CONV_ID, 1)].content["record"]))
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual((data["decision"]["implemented_in_this_version"], data["decision"]["deferred_to_next_version"]), (["D11"], ["D9"]))
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR9@1", HC6, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも", "GD5-021", "neo1-033",
                     "neo3-010", "PMCG3-009", "neo4-079", "PMCG6-031", "GD5-011", "neo4-020", "PF1-008", "ES3-031", HC5, "行っていません", "FC1"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr9-v0.256.md", (ROOT / path).read_text(encoding="utf-8"), path)

    def test_document_lists_every_registered_card_of_the_sites(self):
        """文書の対象のカードは、登録の全体から、効果の型で数えたものと同じ（カード ID で決めない）。"""
        import dataclasses

        from kyuura_engine.cards import load_card_pool

        data = json.loads((ROOT / "docs" / "play-convention-tr9-v0.256.json").read_text(encoding="utf-8"))
        listed = {card for site in data["sites"] for card in site["cards"]}
        registry, found = E.DEFAULT_EFFECTS, set()
        types = (E.MillSelfThenDamage, E.DamageThenMillOwnDeck, E.DamageThenMillReturnTypeEnergy, E.DiscardFireThenMillOpponent, E.CoinsPerOwnEnergyCardsDamageThenMillOpponent)
        for key in registry.attack_keys():
            if isinstance(registry.attack_entry(*dataclasses.astuple(key)).effect, types):
                found.add(str(key))
        for card_id, definition in load_card_pool().definitions.items():
            entry = registry.trainer_entry(card_id) if definition.category == "trainer" else None
            if entry is not None and isinstance(entry.effect, E.DiscardDeckTopThenReturnTypeEnergy):
                found.add(card_id)
        for key, entry in list(E.V0_85_POWERS.items()) + list(E.V0_86_POWERS.items()):
            if isinstance(entry.effect, (E.CoinMillDeckOnEvolve, E.DiscardDeckTopAttachTypeEnergyThenEndTurn)):
                found.add(str(key))
        self.assertEqual(listed, found)


if __name__ == "__main__":
    unittest.main()
