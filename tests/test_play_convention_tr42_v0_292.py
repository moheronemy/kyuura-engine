"""v0.292（docs/play-convention-tr42-v0.292.md）: キョウ秘伝,変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどす効果では、変わり身の術も
いっしょにもどす（NT2）プレイ用の続行規約 PC-NINJA-TRICK-RETURNS-WITH-POKEMON@1（開発用の集合 CS-KYUURA-PLAY-TR42@1）。

利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F9 の案 A）。明示的に選んだ TR42 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない
（NT2 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。v0.65 のテストの盤面: プレイヤー 0 のキョウのドガースに変わり身の術をつける。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR41）は今のまま止まる（自分の「くもがくれガス」・わるいドンファンの手札にもどすワザ・セキチクシティジム）
- TR42: 3 つの経路で、規約の記録（もどすログの直前）と、変わり身の術もいっしょに山札・手札にもどす（トラッシュしない）
- 境界: バトル場からベンチにもどる入れ替え（変わり身の術の入れ替え）のトラッシュは今までと同じ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・決定を待つあいだの保存と復元・先読みの方法・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import AttachEnergy, EndTurn, PlayTrainer, ResolveDecision, UseAttack, UseStadium
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import NINJA_TRICK, SELECT_POKEMON
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr41_v0_291 as T41
from tests.helpers import DARK_DONPHAN, FUCHSIA_CITY_GYM, GRASS, KOGAS_KOFFING, KOGAS_NINJA_TRICK, H, apply_kernel, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_held_cards_v0_31 import mon
from tests.test_instant_trainers_v0_55 import board, use
from tests.test_reactive_decisions_v0_65 import trick_board
from tests.test_switch_return_attacks_v0_94 import F, m

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR42, TR41 = ("CS-KYUURA-PLAY-TR42", 1), ("CS-KYUURA-PLAY-TR41", 1)
CONV_ID = "PC-NINJA-TRICK-RETURNS-WITH-POKEMON"
NT2 = "UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON"
STRICT_SETS = (C.DEFAULT_SET, TR41)
EXISTING_SET_DIGESTS = {**T41.EXISTING_SET_DIGESTS, TR41: "sha256:6959666331237999ac581aad72ef8a754043472147e85f005d3dd666a5b469a6"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "pokemon_id", "cards"]
SMOKE_GAS = 1  # キョウのドガースの「くもがくれガス」（自分と、自分についているすべてのカードを山札にもどす）


def trick_of(state):
    return next(t.card for t in state.players[0].active.trainers if state.cards[t.card].card_id == KOGAS_NINJA_TRICK)


def smoke_gas(key):
    """9 番（プレイヤー 0 の番）。変わり身の術をつけたキョウのドガースに草エネルギー 2 枚。「くもがくれガス」を使える。"""
    state, _ = trick_board()
    state = apply_kernel(state, EndTurn(1))
    grass = next(u for u in state.players[0].hand if state.cards[u].card_id == GRASS)
    state = apply_kernel(state, AttachEnergy(0, grass, state.players[0].active.card))
    return under(state, key)


def donphan(key):
    """8 番（プレイヤー 1 の番）。プレイヤー 1 のわるいドンファンのワザ（「おもて」なら相手のバトル場のポケモンを手札にもどす）。相手は変わり身の術をつけたキョウのドガース。"""
    state, _ = trick_board(opponent=m(DARK_DONPHAN, (F, F)))
    return under(state, key)


def fuchsia(key):
    """プレイヤー 0 の番。セキチクシティジムが場にあり、バトル場のキョウのドガースに変わり身の術（選べる「キョウのポケモン」はこの 1 匹）。"""
    state = use(board([FUCHSIA_CITY_GYM, KOGAS_NINJA_TRICK], active=mon(KOGAS_KOFFING, (GRASS,))), FUCHSIA_CITY_GYM)
    uid = next(u for u in state.players[0].hand if state.cards[u].card_id == KOGAS_NINJA_TRICK)
    return under(apply_kernel(state, PlayTrainer(0, uid)), key)


def answer(state, choices, *sides):
    d = state.decision
    return apply_kernel(with_coin_results(state, *sides) if sides else state, ResolveDecision(d.player, d.id, tuple(choices)))


def run_smoke_gas(key, mode=None):
    kw = {} if mode is None else {"preflight": mode}
    return apply_kernel(with_coin_results(smoke_gas(key).clone(), H), UseAttack(0, SMOKE_GAS), **kw)


def run_donphan(key):
    new = apply_kernel(with_coin_results(donphan(key).clone(), H), UseAttack(1, 0))
    assert new.decision.kind == NINJA_TRICK
    return new, answer(new, (), H)


def run_fuchsia(key):
    new = apply_kernel(with_coin_results(fuchsia(key).clone(), H), UseStadium(0))
    assert new.decision.kind == SELECT_POKEMON
    return new, answer(new, new.decision.options)


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


class RegistrationTest(unittest.TestCase):
    def test_tr42_set_members_and_digests(self):
        spec = C.SETS[TR42]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR41].members), 60)
        self.assertEqual(spec.members, C.SETS[TR41].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR42])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (NT2,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-21", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if NT2 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr42(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(smoke_gas(key), NT2), key)
        found = C.continuation_for(smoke_gas(TR42), NT2)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), NT2, NT2))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_own_attack_stops_before_the_declaration(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    T34.stops(self, with_coin_results(smoke_gas(key), H), UseAttack(0, SMOKE_GAS), NT2, mode)

    def test_opponent_attack_stops_before_the_declaration(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                T34.stops(self, donphan(key), UseAttack(1, 0), NT2)

    def test_fuchsia_gym_stops_before_the_coin(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                T34.stops(self, fuchsia(key), UseStadium(0), NT2)


class AppliesTest(unittest.TestCase):
    def check_returned(self, state, done, zone, kind):
        trick = trick_of(state)
        pid = state.players[0].active.pokemon_id
        [record] = records(done)
        self.assertEqual({k: record[k] for k in FIELDS}, {"player": 0, "pokemon_id": pid, "cards": (trick,)})
        i = next(i for i, e in enumerate(done.log) if e is record or e == record)
        self.assertEqual(done.log[i + 1]["kind"], kind)
        self.assertIn(trick, done.log[i + 1]["trainers"])
        self.assertIn(trick, getattr(done.players[0], zone))
        self.assertNotIn(trick, done.players[0].discard)
        self.assertFalse([e for e in done.log[len(state.log):] if e["kind"] == "discard_attached_trainer"])
        audited(self, done)

    def test_smoke_gas_returns_the_trick_to_the_deck(self):
        state = smoke_gas(TR42)
        results = []
        for mode in (None,) + tuple(PREFLIGHT_MODES):
            with self.subTest(mode=mode):
                done = run_smoke_gas(TR42, mode)
                self.check_returned(state, done, "deck", "return_in_play_to_deck")
                results.append(snap(done))
        self.assertEqual(len(set(results)), 1)

    def test_donphan_returns_the_trick_to_the_owners_hand(self):
        state = donphan(TR42)
        new, done = run_donphan(TR42)
        self.assertFalse(records(new))  # 入れ替えの決定の前には書かない（もどすときに書く）
        self.check_returned(state, done, "hand", "return_in_play_to_hand")

    def test_fuchsia_gym_can_choose_the_tricked_pokemon(self):
        state = fuchsia(TR42)
        new, done = run_fuchsia(TR42)
        self.assertEqual(new.decision.options, (state.players[0].active.pokemon_id,))
        self.assertFalse(new.decision.context_value("unresolved_choices"))
        self.check_returned(state, done, "deck", "return_in_play_to_deck")


class BoundaryTest(unittest.TestCase):
    def test_switching_to_the_bench_still_trashes_the_trick(self):
        """変わり身の術の入れ替えでバトル場からベンチにもどるときは、今までどおりトラッシュする（記録なし。TR41 と同じログ）。"""
        logs = []
        for key in (TR42, TR41):
            state, uid = trick_board()
            state = under(state, key)
            new = apply_kernel(state, UseAttack(1, 0))
            done = answer(new, new.decision.options)
            self.assertIn(uid, done.players[0].discard)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class SnapshotTest(unittest.TestCase):
    def test_restore_while_the_switch_decision_waits(self):
        new, _ = run_donphan(TR42)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(new)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR42))
        self.assertEqual(snap(answer(report.state.clone(), (), H)), snap(answer(new.clone(), (), H)))

    def test_restore_while_the_fuchsia_choice_waits(self):
        new, _ = run_fuchsia(TR42)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(new)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(snap(answer(report.state.clone(), new.decision.options)), snap(answer(new.clone(), new.decision.options)))


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr42(self):
        game = A.HostedGame(with_coin_results(smoke_gas(TR42).clone(), H))
        self.assertEqual(game.submit(UseAttack(0, SMOKE_GAS), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(with_coin_results(smoke_gas(C.DEFAULT_SET).clone(), H))
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, SMOKE_GAS), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for label, done in (("deck", run_smoke_gas(TR42)), ("hand", run_donphan(TR42)[1]), ("stadium", run_fuchsia(TR42)[1])):
            self.assertEqual(s2a_problems(done), [], label)
            for name, change in (("extra_field", lambda log, i: log[i].update(source="x#0")), ("missing_cards", lambda log, i: log[i].pop("cards")),
                                 ("bad_id", lambda log, i: log[i].update(pokemon_id="1")), ("bad_player", lambda log, i: log[i].update(player=2)),
                                 ("other_player", lambda log, i: log[i].update(player=1 - log[i]["player"])),
                                 ("other_pokemon", lambda log, i: log[i].update(pokemon_id=log[i]["pokemon_id"] + 1)),
                                 ("no_cards", lambda log, i: log[i].update(cards=())), ("other_card", lambda log, i: log[i].update(cards=(log[i]["cards"][0] + 1,))),
                                 ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                                 ("wrong_version", lambda log, i: log[i].update(version=2)),
                                 ("missing", lambda log, i: log.pop(i)),
                                 ("moved_after", lambda log, i: log.insert(i + 1, log.pop(i))),
                                 ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                                 ("not_returned", lambda log, i: log.pop(i + 1))):
                with self.subTest(label=label, name=name):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = run_smoke_gas(TR42)
        done.conventions = C.registered_identity(TR41)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = run_donphan(TR42)[1]
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr42-v0.292.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr42-v0.292.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR42[0], 1, C.PINNED_SET_DIGESTS[TR42], len(C.SETS[TR42].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR42@1", NT2, data["convention"]["digest"], data["set"]["digest"], "2026-12-21", "公式の裁定でも"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr42-v0.292.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
