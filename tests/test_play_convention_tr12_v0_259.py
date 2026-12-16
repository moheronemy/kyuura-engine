"""v0.259（docs/play-convention-tr12-v0.259.md）: 特殊能力で選ぶカードが 0 枚になるとき（PW3）のプレイ用の続行規約 PC-POWER-ZERO-CARDS@1
（開発用の集合 CS-KYUURA-PLAY-TR12@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1 の D6: 場所で分ける）。明示的に選んだ TR12 の集合だけで有効。プレイ用の取り決めで、
史実の裁定の確定ではない（PW3 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。既存の版のテストの盤面を使う。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR11）は今のまま止まる（状態・ログ・乱数は変わらない）
- 公開の情報（と自分の手札）で選ぶものがない: TR12 では使えない（規約による不正な操作。回数に数えない。記録なし）。場に出たときの特殊能力は機会を出さない
- 山札に選べるカードがない: TR12 では使えて、選べるもののない決定に答えて、選ばずに山札を切る
- 選べるものがあるのに 0 枚: TR12 では受け付ける（山札を見たなら切る）
- 記録は全員に同じに見え、相手に見せない決定の選べる数を書かない。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UsePokemonPower
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import IllegalActionError, UnsupportedError
from kyuura_engine.observation import HIDDEN_COUNT_KINDS, visible_log
from tests import helpers as H
from tests import test_declared_entry_powers_v0_43 as S43
from tests import test_entry_powers_energy_lifecycle_v0_85 as S85
from tests import test_fossil_hidden_info_v0_47 as S47
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_private_looks_deck_movement_v0_95 as S95
from tests import test_search_evolution_once_attacks_v0_44 as S44
from tests import test_unown_bear_yield_vanish_give_v0_98 as S98
from tests import test_unown_family_powers_v0_96 as S96
from tests import test_unown_idfnj_powers_v0_97 as S97
from tests import test_virtual_attacks_transformation_v0_49 as S49
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR12, TR11 = ("CS-KYUURA-PLAY-TR12", 1), ("CS-KYUURA-PLAY-TR11", 1)
CONV_ID = "PC-POWER-ZERO-CARDS"
PW3 = "UNRESOLVED_POWER_ZERO_CARDS"
NONE_CODE = "NO_CARDS_FOR_POWER"
STRICT_SETS = (C.DEFAULT_SET, TR11)
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W, F, G = H.WATER, H.FIRE, H.GRASS
EXISTING_SET_DIGESTS = {**T11.EXISTING_SET_DIGESTS, TR11: "sha256:ed94ff9422b8277258bcdd2d722b05edbb8b22b29fbec17f33f33d368698990c"}
under, snap, audited, answer, new_kinds = T11.under, T11.snap, T11.audited, T11.answer, T11.new_kinds


def active(state):
    return state.players[0].active.pokemon_id


def use(state, pokemon_id, *coins):
    return apply_kernel(with_coin_results(state, *coins) if coins else state, UsePokemonPower(0, pokemon_id, 0))


# ---------------------------------------------------------------- 盤面（規約集合を置いた、使う前の状態と、使うポケモンの番号）


def soak(key, energy):
    state = under(S43.board(S43.mon(S43.RATTATA, (energy,)), bench=(S43.mon(S43.ERIKAS_BELLSPROUT_40, (G,)),)), key)
    return state, S43.pid_of(state, 0, S43.ERIKAS_BELLSPROUT_40)


def light(key, deck, prizes=6):
    state = under(S43.board(S43.mon(S43.DARK_DRAGONAIR, ()), deck=deck, prizes=prizes), key)
    return state, active(state)


def find(key, deck):
    state = under(S97.FindJoinTest().find_board(deck, prizes=6), key)
    return state, state.players[0].bench[0].pokemon_id


def join(key, deck):
    state = under(S97.board(S97.mon(H.RATTATA), bench=(S97.mon(S97.UJ), S97.mon(S97.UO), S97.mon(S97.UI), S97.mon(S97.UN)), deck=deck), key)
    return state, state.players[0].bench[0].pokemon_id


def unown_y(key, deck):
    state = under(S98.board(S98.mon(S98.UI), bench=(S98.mon(S98.UY),), deck=deck), key)
    return state, S98.pid(state, S98.UY)


def unown_g(key, deck):
    state = under(S98.GiveTest().give_board(deck), key)
    return state, S98.pid(state, S98.UG)


def fire_raise(key, bench_energy):
    state = under(S85.FireRaiseTest().board(bench_energy), key)
    return state, active(state)


def recharge(key, **extra):
    state = under(S85.FireRechargeTest().board(**extra), key)
    return state, active(state)


def prank(key, **extra):
    state = under(S47.board(S47.mon(S47.ROCKET_RATTATA), **extra), key)
    return state, active(state)


def cunning(key):
    state = under(S95.CunningTest().state(()), key)
    return state, active(state)


def observe_empty(key):
    state = under(S96.board(S96.mon(S96.UO), opponent_deck=[]), key)
    return state, active(state)


def shapeshift_none(key):
    state = under(S49.ninetales_board(hand=(S49.R, S49.RATTATA)), key)
    return state, active(state)


# 公開の情報（と自分の手札）で、選ぶもの・見るものがない（名前, 盤面）
PUBLIC_NONE = (
    ("soak_no_energy", lambda key: soak(key, W)),
    ("light_empty_deck", lambda key: light(key, ())),
    ("find_empty_deck", lambda key: find(key, [])),
    ("yield_empty_deck", lambda key: unown_y(key, [])),
    ("give_empty_deck", lambda key: unown_g(key, [])),
    ("raise_no_energy", lambda key: fire_raise(key, (W,))),
    ("recharge_no_card", lambda key: recharge(key, discard=(W,))),
    ("prank_no_deck", lambda key: prank(key, deck=[], prizes=2)),
    ("prank_no_prizes", lambda key: prank(key, deck=[W], prizes=0)),
    ("cunning_empty_deck", cunning),
    ("observe_empty_deck", observe_empty),
    ("shapeshift_no_card", shapeshift_none),
)
# 山札に選べるカードがない（名前, 盤面, 使うときのコイン, 決定の種類）
DECK_NONE = (
    ("light", lambda key: light(key, (S43.FIRE, S43.RATTATA)), (), "search_deck"),
    ("find", lambda key: find(key, [W, H.RATTATA]), (), "search_deck"),
    ("join", lambda key: join(key, [S97.FOSSIL, H.POTION, W]), (), "search_deck"),
    ("yield", lambda key: unown_y(key, [W, W]), (HD,), "attach_from_deck"),
    ("give", lambda key: unown_g(key, [H.RAINBOW_ENERGY, H.POTION]), (HD,), "attach_from_deck"),
)


def summon(key, *, bench=(S43.RATTATA,), deck=S43.SummonMinionsTest.DECK):
    state = under(S43.board(S43.mon(S43.DARK_DRAGONAIR, ()), bench=bench, hand=[S43.DARK_DRAGONITE], deck=deck, prizes=0), key)
    return S43.evolve(state, S43.DARK_DRAGONITE, S43.DARK_DRAGONAIR)


def boss(key, deck):
    state = under(S44.board(S44.mon(S44.GIOVANNIS_MEOWTH, ()), hand=[S44.GIOVANNIS_PERSIAN], deck=deck), key)
    return S44.evolve_pid(state, S44.GIOVANNIS_PERSIAN, active(state))


def increase(key, deck):
    return S97.play_i(under(S97.board(S97.mon(H.RATTATA), bench=(), hand=(S97.UI,), deck=deck), key))


def fire_boost(key, deck=None):
    state = under(S85.FireBoostTest().board([F] * 3 + [W] * 5 if deck is None else deck), key)
    asking = S85.evolve(state, H.TYPHLOSION_PF1)
    return answer(with_coin_results(asking, HD), asking.decision.options)


def accepted(offered):
    return answer(offered, offered.decision.options)


# 場に出たときの特殊能力で、山札に選べるカードがない（名前, 使う機会の決定を待つ状態）
ENTRY_DECK_NONE = (
    ("summon", lambda key: summon(key, deck=(S43.FIRE, S43.DARK_GOLBAT))),
    ("boss", lambda key: boss(key, [S44.POTION])),
    ("increase", lambda key: increase(key, [W, W, W])),
)
# 場に出たときの特殊能力で、公開の情報で使えない（名前, 場に出したあとの状態）
ENTRY_PUBLIC_NONE = (
    ("summon_full_bench", lambda key: summon(key, bench=(S43.RATTATA,) * 5)),
    ("summon_empty_deck", lambda key: summon(key, deck=())),
    ("boss_empty_deck", lambda key: boss(key, [])),
    ("increase_empty_deck", lambda key: increase(key, [])),
)


def soak_waiting(key):
    state, pid = soak(key, G)
    return use(state, pid)


def raise_waiting(key):
    state, pid = fire_raise(key, (F, F, F, W))
    return use(state, pid)


# 選べるものがあるのに 0 枚を選ぶ（名前, 決定を待つ状態, 記録のすぐあとの出来事）
ZERO_CHOSEN = (
    ("soak", soak_waiting, []),
    ("raise", raise_waiting, []),
    ("summon", lambda key: accepted(summon(key)), ["shuffle"]),
    ("fire_boost", fire_boost, ["shuffle"]),
)


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


class RegistrationTest(unittest.TestCase):
    def test_tr12_set_members_and_digests(self):
        spec = C.SETS[TR12]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr11 = C.SETS[TR11]
        self.assertEqual(len(tr11.members), 30)
        self.assertEqual(spec.members, tr11.members + ((CONV_ID, 1),))  # TR11@1 の 30 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR12])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (PW3,))
        self.assertEqual(convention.content["record"], ["player", "pokemon_id", "available"])
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if PW3 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr12(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1), ("CS-KYUURA-PLAY-TR10", 1)):
            self.assertIsNone(E.power_zero_continuation(soak(key, G)[0]), key)
        lookup = E.power_zero_continuation(soak(TR12, G)[0])
        self.assertEqual((lookup.convention, lookup.scene, lookup.code), ((CONV_ID, 1), PW3, PW3))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_declared_powers_still_stop(self):
        for key in STRICT_SETS:
            for name, build in PUBLIC_NONE + tuple(case[:2] for case in DECK_NONE):
                with self.subTest(key=key, case=name):
                    state, pid = build(key)
                    before = snap(state)
                    with self.assertRaises(UnsupportedError) as raised:
                        use(state, pid)
                    self.assertEqual(raised.exception.code, PW3)
                    self.assertEqual(snap(state), before)

    def test_zero_answers_still_stop(self):
        for key in STRICT_SETS:
            for name, build, _ in ZERO_CHOSEN:
                with self.subTest(key=key, case=name):
                    waiting = build(key)
                    before = snap(waiting)
                    with self.assertRaises(UnsupportedError) as raised:
                        answer(waiting, ())
                    self.assertEqual(raised.exception.code, PW3)
                    self.assertEqual(snap(waiting), before)

    def test_entry_powers_still_stop_when_accepted(self):
        for key in STRICT_SETS:
            for name, build in ENTRY_DECK_NONE + ENTRY_PUBLIC_NONE:
                with self.subTest(key=key, case=name):
                    offered = build(key)
                    d = offered.decision
                    self.assertEqual((d.kind, d.context_value("unresolved_code")), ("entry_power", PW3))
                    with self.assertRaises(UnsupportedError) as raised:
                        accepted(offered)
                    self.assertEqual(raised.exception.code, PW3)


class PublicNoneTest(unittest.TestCase):
    def test_declared_powers_cannot_be_used(self):
        for name, build in PUBLIC_NONE:
            with self.subTest(case=name):
                state, pid = build(TR12)
                before = snap(state)
                with self.assertRaises(IllegalActionError) as raised:
                    use(state, pid)
                self.assertEqual((raised.exception.code, raised.exception.convention), (NONE_CODE, f"{CONV_ID}@1"))
                self.assertEqual(snap(state), before)  # 回数に数えない・コインを投げない・記録を書かない

    def test_entry_powers_are_not_offered(self):
        for name, build in ENTRY_PUBLIC_NONE:
            with self.subTest(case=name):
                done = build(TR12)
                self.assertIsNone(done.decision)  # 場に出すことは受け付けて、使う機会を出さない
                self.assertFalse([e for e in done.log if e["kind"] in ("pokemon_power", "convention_applied")])
                audited(self, done)


class DeckNoneTest(unittest.TestCase):
    def test_declared_powers_search_and_shuffle(self):
        for name, build, coins, kind in DECK_NONE:
            with self.subTest(case=name):
                state, pid = build(TR12)
                waiting = use(state, pid, *coins)
                d = waiting.decision
                self.assertEqual((d.kind, d.options, d.min_choices, d.max_choices), (kind, (), 0, 0))  # 選べるもののない決定
                audited(self, waiting)
                done = answer(waiting, ())
                record = done.log[len(waiting.log)]
                self.assertEqual((record["kind"], record["convention"], record["code"], record["player"], record["pokemon_id"]),
                                 ("convention_applied", CONV_ID, PW3, 0, pid))
                self.assertNotIn("available", record)  # 山札の中身の数は書かない
                self.assertEqual(new_kinds(waiting, done)[1:], ["shuffle"])
                self.assertIsNone(done.decision)
                self.assertEqual(sorted(done.players[0].deck), sorted(state.players[0].deck))
                self.assertEqual(done.players[0].hand, state.players[0].hand)
                with self.assertRaises(IllegalActionError) as raised:  # この番の 1 回は使った
                    use(done, pid)
                self.assertEqual(raised.exception.code, "POWER_ALREADY_USED")
                audited(self, done)

    def test_the_decision_looks_the_same_to_the_opponent(self):
        """山札に選べるカードがあってもなくても、相手・観戦者に見える決定は同じ（決定の有無・形で山札の中身を伝えない）。"""
        from kyuura_engine.observation import observe

        none_state, none_pid = light(TR12, (S43.FIRE, S43.RATTATA))
        some_state, some_pid = light(TR12, (S43.FIRE, S43.DARK_GOLBAT))
        none, some = use(none_state, none_pid), use(some_state, some_pid)
        self.assertEqual((some.decision.min_choices, some.decision.max_choices, len(some.decision.options)), (1, 1, 1))  # あれば、かならず 1 枚選ぶ
        for viewer in (1, None):
            self.assertEqual(observe(none, viewer)["decision"], observe(some, viewer)["decision"])

    def test_tails_does_not_search(self):
        state, pid = unown_y(TR12, [W, W])
        done = use(state, pid, TL)
        self.assertIsNone(done.decision)
        self.assertEqual(new_kinds(state, done), ["pokemon_power", "coin_flip"])

    def test_entry_powers_search_and_shuffle(self):
        for name, build in ENTRY_DECK_NONE:
            with self.subTest(case=name):
                offered = build(TR12)
                d = offered.decision
                self.assertEqual((d.kind, d.context_value("unresolved_choices", ())), ("entry_power", ()))
                audited(self, offered)
                waiting = accepted(offered)
                self.assertEqual((waiting.decision.options, waiting.decision.min_choices, waiting.decision.max_choices), ((), 0, 0))
                audited(self, waiting)
                done = answer(waiting, ())
                self.assertEqual(new_kinds(waiting, done)[:2], ["convention_applied", "shuffle"])
                self.assertNotIn("available", record_of(done))
                self.assertIsNone(done.decision)
                audited(self, done)
                declined = answer(offered, ())  # 使わないことも選べる（山札を切らない）
                self.assertEqual(new_kinds(offered, declined), ["entry_power_declined"])

    def test_found_cards_are_handled_as_before(self):
        """山札に選べるカードがあるときの処理は、TR12 でも既定の集合と同じログ（規約の記録はない）。"""
        logs = []
        for key in (TR12, C.DEFAULT_SET):
            state, pid = light(key, (S43.FIRE, S43.DARK_GOLBAT), prizes=0)  # 既定の集合でも、山札の進化カードを確かめられる盤面（サイド 0 枚）
            waiting = use(state, pid)
            done = answer(waiting, waiting.decision.options)
            self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])


class ZeroChosenTest(unittest.TestCase):
    def test_zero_is_recorded_and_nothing_moves(self):
        for name, build, following in ZERO_CHOSEN:
            with self.subTest(case=name):
                waiting = build(TR12)
                self.assertTrue(waiting.decision.options)
                done = answer(waiting, ())
                record = done.log[len(waiting.log)]
                self.assertEqual((record["kind"], record["convention"], record["version"], record["scene"], record["code"], record["player"]),
                                 ("convention_applied", CONV_ID, 1, PW3, PW3, 0))
                hidden = waiting.decision.kind in HIDDEN_COUNT_KINDS
                self.assertEqual("available" in record, not hidden)
                if not hidden:
                    self.assertEqual(record["available"], len(waiting.decision.options))
                self.assertEqual(new_kinds(waiting, done)[1:], following)
                self.assertIsNone(done.decision)
                for player in (0, 1):
                    before, after = ([(x.card, tuple(x.energy), x.damage) for x in s.players[player].in_play()] for s in (waiting, done))
                    self.assertEqual(before, after)
                audited(self, done)

    def test_the_use_counts_for_the_turn(self):
        for build in (soak_waiting, raise_waiting):
            waiting = build(TR12)
            done = answer(waiting, ())
            with self.assertRaises(IllegalActionError) as raised:
                use(done, record_of(done)["pokemon_id"])
            self.assertEqual(raised.exception.code, "POWER_ALREADY_USED")

    def test_positive_answers_are_the_same_as_the_default_set(self):
        for name, build, _ in ZERO_CHOSEN:
            with self.subTest(case=name):
                logs = []
                for key in (TR12, C.DEFAULT_SET):
                    waiting = build(key)
                    done = answer(waiting, waiting.decision.options[:1])
                    self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_zero_only_in_tr12(self):
        waiting = soak_waiting(TR12)
        game = A.HostedGame(waiting.clone())
        d = waiting.decision
        self.assertEqual(game.submit(ResolveDecision(d.player, d.id, ()), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(answer(waiting, ())))
        strict = soak_waiting(C.DEFAULT_SET)
        game = A.HostedGame(strict.clone())
        d = strict.decision
        before = snap(game.state)
        self.assertNotEqual(game.submit(ResolveDecision(d.player, d.id, ()), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        for build in (soak_waiting, lambda key: use(*light(key, (S43.FIRE, S43.RATTATA)))):
            waiting = build(TR12)
            report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(waiting)))
            self.assertEqual(report.status, "restored")
            self.assertEqual(report.state.conventions, C.registered_identity(TR12))
            self.assertEqual(snap(answer(report.state, ())), snap(answer(waiting, ())))


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = answer(soak_waiting(TR12), ())
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("extra_field", lambda log, i: log[i].update(source="PMCG5-010")), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("wrong_player", lambda log, i: log[i].update(player=1)), ("negative", lambda log, i: log[i].update(available=-1)),
                              ("not_a_number", lambda log, i: log[i].update(available=True)), ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POKEDEX_UP_TO_ZERO")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                              ("processed_after_zero", lambda log, i: log.insert(i + 1, {"kind": "move_energy", "turn": log[i]["turn"], "player": 0}))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = answer(soak_waiting(TR12), ())
        done.conventions = C.registered_identity(TR11)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_holds_no_card(self):
        for build, fields in ((soak_waiting, {"player", "pokemon_id", "available"}), (fire_boost, {"player", "pokemon_id"}),
                              (lambda key: use(*light(key, (S43.FIRE, S43.RATTATA))), {"player", "pokemon_id"})):
            done = answer(build(TR12), ())
            records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
            self.assertEqual(records[0], records[1])
            self.assertEqual(records[0], records[2])
            self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, fields)


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr12-v0.259.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr12-v0.259.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR12[0], 1, C.PINNED_SET_DIGESTS[TR12], len(C.SETS[TR12].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertEqual(data["convention"]["illegal_code_when_none"], E.POWER_ZERO_NONE_CODE)
        self.assertFalse(data["set"]["default_set_changed"])
        registry = E.DEFAULT_EFFECTS
        for power in data["powers"]:
            for card in power["cards"]:
                self.assertEqual(type(registry.power_entry(card, 0).effect).__name__, power["effect"], card)
                self.assertIn(card, doc)
            self.assertTrue(set(power["handling"]) <= {"zero_chosen", "deck_none", "public_none", "own_hand_none"}, power["effect"])
        self.assertEqual(len(data["powers"]), 16)
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR12@1", PW3, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも", NONE_CODE,
                     "行っていません", "実装の読み方", "PC-UP-TO-ZERO-CHOICE"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr12-v0.259.md", (ROOT / path).read_text(encoding="utf-8"), path)

    def test_every_power_that_raises_the_code_is_listed(self):
        """PW3 を投げる特殊能力の型（effects.py の ``_power_zero_cards``・続行規約の補助を呼ぶ型）は、どれも文書の表にある。"""
        import inspect

        data = json.loads((ROOT / "docs" / "play-convention-tr12-v0.259.json").read_text(encoding="utf-8"))
        words = ("_power_zero_cards(", "power_zero_unusable(", "power_zero_accepted(", "power_deck_search_problem(", "_power_deck_target_unconfirmed(", "power_search_none(")
        raising = sorted(name for name, cls in vars(E).items()
                         if inspect.isclass(cls) and issubclass(cls, E.PowerEffect) and cls.__module__ == E.__name__
                         and any(word in inspect.getsource(cls) for word in words))
        self.assertEqual(raising, sorted(power["effect"] for power in data["powers"]))


if __name__ == "__main__":
    unittest.main()
