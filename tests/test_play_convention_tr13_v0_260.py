"""v0.260（docs/play-convention-tr13-v0.260.md）: ［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンを対象にするトレーナー（LB1）のプレイ用の続行規約
PC-LEGEND-BODY-TRAINER-TARGET@1（開発用の集合 CS-KYUURA-PLAY-TR13@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D1 の案 A: 対象に選べて、トレーナーは使ったことになる。そのポケモンへの効果だけが起こらない）。
明示的に選んだ TR13 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（LB1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。v0.117 のテストの盤面を使う。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会・型の印）
- 厳密側（既定の集合と TR12）は今のまま止まる（状態・ログ・乱数は変わらない）
- 処理の段が効果を受けないポケモンを変える（プラスパワー・なんでもなおし・ポケモンいれかえ・突風）: TR13 では、その段を行わずに使い終える
- 決定で効果を受けないポケモン・そのカードを選ぶ（きずぐすり・ディフェンダー・エネルギー・リムーブ・超エネルギーリムーブ）: TR13 では選べて、効果を与えずに使い終える
- ほかを選ぶ答え・効果を受けるポケモンは、既定の集合と同じログ。印のないトレーナーは TR13 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import inspect
import json
import pathlib
import unittest

from kyuura_engine import PlayTrainer, ResolveDecision
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr12_v0_259 as T12
from tests import test_retreat_return_active_powers_v0_117 as V
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR13, TR12 = ("CS-KYUURA-PLAY-TR13", 1), ("CS-KYUURA-PLAY-TR12", 1)
CONV_ID = "PC-LEGEND-BODY-TRAINER-TARGET"
LB1 = "UNRESOLVED_LEGEND_BODY_TRAINER_TARGET"
STRICT_SETS = (C.DEFAULT_SET, TR12)
EXISTING_SET_DIGESTS = {**T12.EXISTING_SET_DIGESTS, TR12: "sha256:b5ff6198a7fc46aeeb3f5cefefc6dd8dc444bbe8e0358f9b3fa62acbb3c42288"}
under, snap, audited, answer, new_kinds = T11.under, T11.snap, T11.audited, T11.answer, T11.new_kinds
board, mon, play, uid = V.board, V.mon, V.play, V.uid
RAIKOU, SUICUNE, L, F, W = V.RAIKOU, V.SUICUNE, V.L, V.F, V.W
APPLIED = ["convention_applied", "trainer_effect_blocked", "discard_trainer"]
# 効果の登録の型の印（legend_body_no_effect）を持つ型
FLAGGED = ("AttachedAttackBonus", "AttachedDamageReduction", "CureSpecialConditionsTrainer", "DiscardAttachedEnergyTrainer", "RemoveDamageCounters", "SwitchOpponentWithBench",
           "SwitchWithBench")

# 使うと、処理の段が効果を受けないポケモンを変える（名前, 盤面, トレーナー, 効果を受けないポケモンの持ち主）。決定のないもの
STEP = (
    ("pluspower", lambda: board(mon(RAIKOU, (L,)), hand=(H.PLUSPOWER,)), H.PLUSPOWER, 0),
    ("full_heal", lambda: board(mon(RAIKOU, (L,), confusion=True), hand=(H.FULL_HEAL,)), H.FULL_HEAL, 0),
)
# 控えを選ぶ決定のあとの段が、効果を受けないポケモンを変える（入れ替え）
SWITCHES = (
    ("switch", lambda: board(mon(RAIKOU, (L,)), hand=(H.SWITCH,)), H.SWITCH, 0),
    ("gust", lambda: board(mon(H.HITMONCHAN, (F,)), opponent=mon(SUICUNE, (W,)), hand=(H.GUST,)), H.GUST, 1),
)
# 決定で、効果を受けないポケモン・そのカードを選ぶ（名前, 盤面, トレーナー, 効果を受けないポケモンの持ち主）
CHOSEN = (
    ("potion", lambda: board(mon(RAIKOU, (L,), damage=20), bench=(mon(H.RATTATA, damage=10),), hand=(H.POTION,)), H.POTION, 0),
    ("potion_only_target", lambda: board(mon(RAIKOU, (L,), damage=20), hand=(H.POTION,)), H.POTION, 0),
    ("defender", lambda: board(mon(RAIKOU, (L,)), hand=(H.DEFENDER,)), H.DEFENDER, 0),
    ("energy_removal", lambda: board(mon(H.HITMONCHAN, (F,)), opponent=mon(SUICUNE, (W,)), opponent_bench=(mon(H.RATTATA, (W,)),), hand=(H.ENERGY_REMOVAL,)),
     H.ENERGY_REMOVAL, 1),
    ("energy_removal_only_target", lambda: board(mon(H.HITMONCHAN, (F,)), opponent=mon(RAIKOU, (L,)), hand=(H.ENERGY_REMOVAL,)), H.ENERGY_REMOVAL, 1),
)


def field(state):
    return [[(x.pokemon_id, x.card, x.damage, tuple(x.energy), tuple(t.card for t in x.trainers), tuple(sorted(x.conditions.names()))) for x in side.in_play()]
            for side in state.players]


def immune(state, owner):
    return state.players[owner].active.pokemon_id


def waiting_choice(key, build, trainer):
    """決定を待つ状態と、効果を与えずに終える選択。"""
    asked = play(under(build(), key), trainer)
    return asked, tuple(asked.decision.context_value("legend_body_no_effect", ()))


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


class RegistrationTest(unittest.TestCase):
    def test_tr13_set_members_and_digests(self):
        spec = C.SETS[TR13]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr12 = C.SETS[TR12]
        self.assertEqual(len(tr12.members), 31)
        self.assertEqual(spec.members, tr12.members + ((CONV_ID, 1),))  # TR12@1 の 31 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR13])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (LB1,))
        self.assertEqual(convention.content["record"], ["player", "pokemon_id", "card"])
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if LB1 in c.scenes], [(CONV_ID, 1), ("PC-LEGEND-BODY-TRAINER-TARGET-ALL", 1)])  # v0.565: 残りのトレーナーも持つ規約（TR163。同じ集合には入れない）

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr13_and_only_for_marked_effects(self):
        def lookup(key, trainer):
            state = under(board(mon(RAIKOU, (L,)), hand=(trainer,)), key)
            return E.legend_body_no_effect_lookup(state, E.TrainerUse(0, uid(state, trainer), trainer))

        for key in STRICT_SETS + ((C.S2A_SET_ID, 1), ("CS-KYUURA-PLAY-TR3", 1)):
            self.assertIsNone(lookup(key, H.SWITCH), key)
        found = lookup(TR13, H.SWITCH)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), LB1, LB1))
        for trainer in (H.SUPER_POTION, H.SCOOP_UP, H.POKEMON_CENTER):  # 印のない型
            self.assertIsNone(lookup(TR13, trainer), trainer)

    def test_marked_effect_types(self):
        marked = sorted(name for name, cls in vars(E).items()
                        if inspect.isclass(cls) and issubclass(cls, E.TrainerEffect) and cls.__module__ == E.__name__ and cls.legend_body_no_effect)
        self.assertEqual(marked, sorted(FLAGGED))
        self.assertFalse(E.TrainerEffect.legend_body_no_effect)

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_playing_still_stops(self):
        """段が効果を受けないポケモンを変えるトレーナー・選べるものがすべて止める選択のトレーナーは、使う前に LB1（状態・乱数・ログは変わらない）。"""
        only = tuple(case for case in CHOSEN if case[0].endswith("only_target"))
        for key in STRICT_SETS:
            for name, build, trainer, _ in STEP + SWITCHES + only:
                with self.subTest(key=key, case=name):
                    state = under(build(), key)
                    before = snap(state)
                    with self.assertRaises(UnsupportedError) as raised:
                        play(state, trainer)
                    self.assertEqual(raised.exception.code, LB1)
                    self.assertEqual(snap(state), before)

    def test_choosing_the_immune_pokemon_still_stops(self):
        for key in STRICT_SETS:
            for name, build, trainer, owner in CHOSEN:
                if name.endswith("only_target"):
                    continue
                with self.subTest(key=key, case=name):
                    asked, passed = waiting_choice(key, build, trainer)
                    self.assertEqual(passed, ())
                    stops = asked.decision.context_value("legend_body_choices", ())
                    self.assertTrue(stops)
                    self.assertEqual(asked.decision.context_value("unresolved_choices", ()), stops)
                    before = snap(asked)
                    with self.assertRaises(UnsupportedError) as raised:
                        answer(asked, stops[:1])
                    self.assertEqual(raised.exception.code, LB1)
                    self.assertEqual(snap(asked), before)


class NoEffectTest(unittest.TestCase):
    def finished(self, state, done, trainer, owner, card):
        """使ったことになる: 手札からトラッシュへ。場は変わらない。記録は、使ったプレイヤー・効果を受けないポケモン・トレーナーのカード。"""
        self.assertEqual(field(done), field(state))
        self.assertIsNone(done.decision)
        self.assertIsNone(done.trainer_in_use)
        self.assertNotIn(card, done.players[0].hand)
        self.assertEqual(done.players[0].discard[-1], card)
        record = record_of(done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"], record["player"], record["pokemon_id"], record["card"]),
                         (CONV_ID, 1, LB1, LB1, 0, immune(state, owner), card))
        blocked = [e for e in done.log if e["kind"] == "trainer_effect_blocked"]
        self.assertEqual([(e["player"], e["pokemon_id"], e["trainer_card"]) for e in blocked], [(owner, immune(state, owner), card)])
        audited(self, done)

    def test_a_step_that_reaches_the_immune_pokemon_is_not_done(self):
        for name, build, trainer, owner in STEP:
            with self.subTest(case=name):
                state = under(build(), TR13)
                card = uid(state, trainer)
                done = play(state, trainer)
                self.assertEqual(new_kinds(state, done), ["play_trainer"] + APPLIED)
                self.assertEqual(repr(done.rng.getstate()), repr(state.rng.getstate()))
                self.finished(state, done, trainer, owner, card)

    def test_a_switch_of_the_immune_pokemon_does_not_happen(self):
        for name, build, trainer, owner in SWITCHES:
            with self.subTest(case=name):
                state = under(build(), TR13)
                card = uid(state, trainer)
                asked = play(state, trainer)
                d = asked.decision
                self.assertEqual((d.kind, d.options, d.context_value("unresolved_choices", ())),
                                 ("select_pokemon", tuple(x.pokemon_id for x in state.players[owner].bench), ()))  # 控えは今までどおり選ぶ
                audited(self, asked)
                done = answer(asked, d.options[:1])
                self.assertEqual(new_kinds(asked, done), APPLIED)
                self.finished(state, done, trainer, owner, card)

    def test_choosing_the_immune_pokemon_gives_no_effect(self):
        for name, build, trainer, owner in CHOSEN:
            with self.subTest(case=name):
                state = under(build(), TR13)
                card = uid(state, trainer)
                asked, passed = waiting_choice(TR13, build, trainer)
                d = asked.decision
                self.assertTrue(passed)
                self.assertTrue(set(passed) <= set(d.options))
                self.assertEqual(d.context_value("legend_body_choices", ()), ())
                self.assertFalse(set(passed) & set(d.context_value("unresolved_choices", ())))  # 選べる（止める選択ではない）
                audited(self, asked)
                done = answer(asked, passed[:1])
                self.assertEqual(new_kinds(asked, done), APPLIED)
                self.finished(state, done, trainer, owner, card)

    def test_super_energy_removal_keeps_the_paid_cost(self):
        """超エネルギーリムーブ: 自分のエネルギーカードをトラッシュする条件は払ったまま、相手の効果を受けないポケモンのエネルギーカードはトラッシュしない。"""
        state = under(board(mon(H.HITMONCHAN, (F, F)), opponent=mon(SUICUNE, (W, W)), hand=(H.SUPER_ENERGY_REMOVAL,)), TR13)
        card = uid(state, H.SUPER_ENERGY_REMOVAL)
        asked = play(state, H.SUPER_ENERGY_REMOVAL)
        paid = answer(asked, asked.decision.options[:1])
        d = paid.decision
        target = immune(state, 1)
        self.assertEqual((d.kind, d.context_value("legend_body_no_effect", ())), ("select_pokemon", (target,)))
        done = answer(paid, (target,))
        self.assertEqual(new_kinds(paid, done), APPLIED)
        self.assertEqual((len(done.players[0].active.energy), len(done.players[1].active.energy)), (1, 2))
        self.assertEqual((record_of(done)["pokemon_id"], record_of(done)["card"]), (target, card))
        self.assertIsNone(done.decision)
        audited(self, done)

    def test_other_choices_are_the_same_as_the_default_set(self):
        """効果を受けないポケモンのほかを選ぶ答えは、TR13 でも既定の集合と同じログ（規約の記録はない）。"""
        for name, build, trainer, owner in CHOSEN:
            if name.endswith("only_target"):
                continue
            with self.subTest(case=name):
                logs = []
                for key in (TR13, C.DEFAULT_SET):
                    asked = play(under(build(), key), trainer)
                    special = set(asked.decision.context_value("legend_body_no_effect", ())) | set(asked.decision.context_value("unresolved_choices", ()))
                    other = next(o for o in asked.decision.options if o not in special)
                    done = answer(asked, (other,))
                    self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])

    def test_a_pokemon_that_receives_the_effect_is_handled_as_before(self):
        """［でんせつのからだ］がベンチにいる（はたらかない）とき・持っていないポケモンは、TR13 でも既定の集合と同じログ。"""
        builds = (
            (lambda: board(mon(H.HITMONCHAN, (F,)), bench=(mon(RAIKOU, (L,)),), hand=(H.SWITCH,)), H.SWITCH),
            (lambda: board(mon(H.HITMONCHAN, (F,)), hand=(H.PLUSPOWER,)), H.PLUSPOWER),
            (lambda: board(mon(H.HITMONCHAN, (F,)), opponent=mon(H.RATTATA), opponent_bench=(mon(RAIKOU, (L,)),), hand=(H.GUST,)), H.GUST),
        )
        for build, trainer in builds:
            with self.subTest(trainer=trainer):
                logs = []
                for key in (TR13, C.DEFAULT_SET):
                    done = play(under(build(), key), trainer)
                    if done.decision is not None:
                        self.assertEqual(done.decision.context_value("legend_body_no_effect", ()), ())
                        done = answer(done, done.decision.options[:1])
                    self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])

    def test_unmarked_trainers_still_stop(self):
        """印のない型（同じ段に条件の支払いがある・場をはなれさせる）は、TR13 でも LB1 で止まる。"""
        scoop = under(board(mon(RAIKOU, (L,)), hand=(H.SCOOP_UP,)), TR13)
        before = snap(scoop)
        with self.assertRaises(UnsupportedError) as raised:
            done = play(scoop, H.SCOOP_UP)
            if done.decision is not None:
                answer(done, (immune(scoop, 0),))
        self.assertEqual(raised.exception.code, LB1)
        self.assertEqual(snap(scoop), before)
        potion = under(board(mon(RAIKOU, (L, L), damage=40), bench=(mon(H.RATTATA, (W,), damage=10),), hand=(H.SUPER_POTION,)), TR13)
        asked = play(potion, H.SUPER_POTION)
        self.assertEqual(asked.decision.context_value("legend_body_no_effect", ()), ())
        stops = asked.decision.context_value("legend_body_choices", ())
        self.assertTrue(stops)
        with self.assertRaises(UnsupportedError) as raised:
            answer(asked, stops[:1])
        self.assertEqual(raised.exception.code, LB1)

    def test_effects_on_several_pokemon_are_unchanged(self):
        """ポケモンセンター（効果を受けないポケモンだけを除いて続ける。v0.117）は、TR13 でも同じログ（規約の記録はない）。"""
        logs = []
        for key in (TR13, C.DEFAULT_SET):
            state = under(board(mon(V.ENTEI, (V.FR,), damage=20), bench=(mon(H.RATTATA, (W,), damage=10),), hand=(H.POKEMON_CENTER,)), key)
            logs.append([dict(e) for e in play(state, H.POKEMON_CENTER).log])
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr13(self):
        state = under(board(mon(RAIKOU, (L,)), hand=(H.PLUSPOWER,)), TR13)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(PlayTrainer(0, uid(state, H.PLUSPOWER)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(play(state, H.PLUSPOWER)))
        strict = under(board(mon(RAIKOU, (L,)), hand=(H.PLUSPOWER,)), C.DEFAULT_SET)
        game = A.HostedGame(strict.clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(PlayTrainer(0, uid(strict, H.PLUSPOWER)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        for name, build, trainer, _ in SWITCHES + CHOSEN[:1]:
            with self.subTest(case=name):
                asked = play(under(build(), TR13), trainer)
                pick = (asked.decision.context_value("legend_body_no_effect", ()) or asked.decision.options)[:1]
                report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
                self.assertEqual(report.status, "restored")
                self.assertEqual(report.state.conventions, C.registered_identity(TR13))
                self.assertEqual(snap(answer(report.state, pick)), snap(answer(asked, pick)))


class AuditTest(unittest.TestCase):
    def done(self):
        state = under(board(mon(RAIKOU, (L,)), hand=(H.PLUSPOWER,)), TR13)
        return play(state, H.PLUSPOWER)

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = self.done()
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("extra_field", lambda log, i: log[i].update(available=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("missing_card", lambda log, i: log[i].pop("card")), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")), ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)), ("other_card", lambda log, i: log[i].update(card=9999)),
                              ("no_blocked_record", lambda log, i: log.pop(i + 1)),
                              ("not_discarded", lambda log, i: log.__setitem__(i + 2, {**log[i + 2], "kind": "attach_trainer"}))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR12)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] in ("convention_applied", "trainer_effect_blocked")] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "pokemon_id", "card"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr13-v0.260.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr13-v0.260.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR13[0], 1, C.PINNED_SET_DIGESTS[TR13], len(C.SETS[TR13].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual(sorted(item["effect"] for item in data["trainers"]), sorted(FLAGGED))
        registry = E.DEFAULT_EFFECTS
        for item in data["trainers"]:
            self.assertTrue(item["cards"], item["effect"])
            for card in item["cards"]:
                self.assertEqual(type(registry.trainer_entry(card).effect).__name__, item["effect"], card)
            self.assertIn(item["name"], doc)
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR13@1", LB1, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも",
                     "行っていません", "実装の読み方", "印のない", "trainer_effect_blocked"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr13-v0.260.md", (ROOT / path).read_text(encoding="utf-8"), path)

    def test_every_card_of_a_marked_type_is_listed(self):
        """印のある型で登録したトレーナーの版は、どれも JSON の一覧にある（再録の版をふくむ）。"""
        data = json.loads((ROOT / "docs" / "play-convention-tr13-v0.260.json").read_text(encoding="utf-8"))
        listed = {card: item["effect"] for item in data["trainers"] for card in item["cards"]}
        registry = E.DEFAULT_EFFECTS
        cards = json.loads((ROOT / "kyuura_engine" / "data" / "kyuura_cards.json").read_text(encoding="utf-8"))
        cards = cards["cards"] if isinstance(cards, dict) else cards
        found = {}
        for card in cards:
            if card.get("category") != "trainer":
                continue
            entry = registry.trainer_entry(card["id"])
            if entry is not None and entry.effect.legend_body_no_effect:
                found[card["id"]] = type(entry.effect).__name__
        self.assertEqual(listed, found)


if __name__ == "__main__":
    unittest.main()
