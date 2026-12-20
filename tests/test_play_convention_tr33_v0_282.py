"""v0.282（docs/play-convention-tr33-v0.282.md）: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を、写したポケモンが持つプレイ用の続行規約
PC-COPIED-SELF-ATTACK-LOCK-HELD@1（開発用の集合 CS-KYUURA-PLAY-TR33@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の G1: 効果はワザを使ったポケモンが持ち、次の自分の番、そのワザを写して使うこともできない）。
明示的に選んだ TR33 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（エンジンの未対応の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・経路つきの照会）
- 厳密側（既定の集合と TR32）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR33: ピッピの「ゆびをふる」で「あわあわ」（コインの「うら」）・「メガバーン」（いつも）を写すと、止めずに効果を写したピッピが持ち、次の自分の番は同じワザを
  写せない（選べない）。その次の自分の番には、また写せる。ピジョンの「オウムがえし」も同じ
- この規約で続けない場面（使えなくなるのが別のワザ（ワンリキーの「きあいいっぱつ」）・ほかの要素が未対応（「つるぎのまい」）・使えない番に写せるワザがほかにない・
  「オウムがえし」で使えない番に同じワザを受けた）は、TR33 でも今までの停止
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution.programs import COPIED_SELF_ATTACK_LOCK_PATH
from kyuura_engine.state import CannotUseOwnAttack
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr32_v0_281 as T32
from tests.helpers import apply_kernel, with_coin_results
from tests.log_audit import s2a_problems
from tests.test_retreat_return_active_powers_v0_117 import board, mon

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR33, TR32 = ("CS-KYUURA-PLAY-TR33", 1), ("CS-KYUURA-PLAY-TR32", 1)
CONV_ID = "PC-COPIED-SELF-ATTACK-LOCK-HELD"
COPY_CODE, MIRROR_CODE = "UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK"
STRICT_SETS = (C.DEFAULT_SET, TR32)
EXISTING_SET_DIGESTS = {**T32.EXISTING_SET_DIGESTS, TR32: "sha256:8a4e23646a8394452b36224517d7c400783609690369180e8fa21d8b92fb1202"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "copied"]
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W = H.WATER
METRONOME, MIRROR_MOVE = 1, 1  # ピッピの「ゆびをふる」・ピジョンの「オウムがえし」の位置
BUBBLE = f"{H.MISTYS_POLIWAG}#0"  # カスミのニョロモの「あわあわ」（20。コインを投げて「うら」なら、次の自分の番、このカードは「あわあわ」を使えない）
MEGA_BURN = f"{H.SABRINAS_ALAKAZAM}#0"  # ナツメのフーディンの「メガバーン」（60。次の自分の番、このカードは「メガバーン」を使えない）
SOURCE = f"{H.CLEFAIRY}#{METRONOME}"
POLIWAG = mon(H.MISTYS_POLIWAG, (W, W))
ALAKAZAM = mon(H.SABRINAS_ALAKAZAM, (W, W), evolved_from=[H.SABRINAS_ABRA, H.SABRINAS_KADABRA])
MACHOP_ES2 = "ES2-021"  # ワンリキー（きあいいっぱつ: コインを投げて「うら」なら、次の自分の番、このカードは「どつく」を使えない）


# ---------------------------------------------------------------- 盤面


def clefairy(key, opponent=POLIWAG):
    """7 番。プレイヤー 0 のピッピ（エネルギー 4 枚）が、相手の対戦ポケモンに「ゆびをふる」を使う前。"""
    return under(board(mon(H.CLEFAIRY, (W, W, W, W)), opponent=opponent, bench=(H.RATTATA,), opponent_bench=(H.RATTATA,)), key)


def use(state, index, *coins):
    state = with_coin_results(state, *coins) if coins else state
    return apply_kernel(state, UseAttack(state.current_player, index))


def answer(state, choice, *coins):
    state = with_coin_results(state, *coins) if coins else state
    d = state.decision
    return apply_kernel(state, ResolveDecision(d.player, d.id, (choice,)))


def copied(key, opponent, choice, *coins):
    """「ゆびをふる」で相手の ``choice`` 番目のワザを使う（決定があれば答える）。"""
    state = clefairy(key, opponent)
    waiting = use(state, METRONOME) if opponent is POLIWAG else use(state, METRONOME, *coins)
    done = answer(waiting, choice, *coins) if waiting.decision is not None and waiting.decision.kind == "select_attack" else waiting
    return state, done


def next_own_turn(state):
    """相手（プレイヤー 1）の番を、ワザを使わずに終える。"""
    return apply_kernel(state, EndTurn(1))


def records(done, convention=CONV_ID):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == convention]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


def locks(state):
    return [(e.attack_card, e.attack_index, e.target_attack_index, e.source_card, e.created_turn, e.active_turn)
            for e in state.players[0].active.persistent_effects if isinstance(e, CannotUseOwnAttack)]


class RegistrationTest(unittest.TestCase):
    def test_tr33_set_members_and_digests(self):
        spec = C.SETS[TR33]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr32 = C.SETS[TR32]
        self.assertEqual(len(tr32.members), 51)
        self.assertEqual(spec.members, tr32.members + ((CONV_ID, 1),))  # TR32@1 の 51 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR33])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (COPY_CODE, MIRROR_CODE))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertEqual(convention.content["paths"], [COPIED_SELF_ATTACK_LOCK_PATH])
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertIn("copied", C.APPLIED_FIELDS)

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr33_and_only_for_the_path(self):
        for code in (COPY_CODE, MIRROR_CODE):
            for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
                self.assertIsNone(C.continuation_for_path(clefairy(key), code, COPIED_SELF_ATTACK_LOCK_PATH), (key, code))
            found = C.continuation_for_path(clefairy(TR33), code, COPIED_SELF_ATTACK_LOCK_PATH)
            self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), code, code))
            self.assertIsNone(C.continuation_for_path(clefairy(TR33), code, "next_turn_attack_damage"))  # ほかの未対応の要素は決めていない

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            with self.subTest(key=key, attack="あわあわ"):
                waiting = use(clefairy(key), METRONOME)
                self.assertIn(0, waiting.decision.context_value("unsupported_choices"))
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    stops(self, waiting, ResolveDecision(0, waiting.decision.id, (0,)), COPY_CODE, mode)
            with self.subTest(key=key, attack="メガバーン"):
                for mode in (None,) + tuple(PREFLIGHT_MODES):
                    stops(self, clefairy(key, ALAKAZAM), UseAttack(0, METRONOME), COPY_CODE, mode)


class AppliesTest(unittest.TestCase):
    def check_record(self, state, done, copied_key, after_kind):
        [record] = records(done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, COPY_CODE, COPY_CODE))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["copied"]), (0, SOURCE, state.players[0].active.pokemon_id, copied_key))
        kinds = new_kinds(state, done)
        at = kinds.index("convention_applied")
        self.assertEqual(kinds[at - 2:at + 2], ["copy_attack", "damage", "convention_applied", after_kind])
        audited(self, done)

    def test_bubble_tails_gives_the_lock_to_the_copier(self):
        state, done = copied(TR33, POLIWAG, 0, TL)
        self.check_record(state, done, BUBBLE, "coin_flip")
        self.assertEqual(locks(done), [(H.MISTYS_POLIWAG, 0, 0, state.players[0].active.card, 7, 9)])
        self.assertEqual(done.players[1].active.damage, 20)

    def test_bubble_heads_gives_no_lock(self):
        state, done = copied(TR33, POLIWAG, 0, HD)
        self.check_record(state, done, BUBBLE, "coin_flip")
        self.assertEqual(locks(done), [])

    def test_mega_burn_always_gives_the_lock(self):
        state, done = copied(TR33, ALAKAZAM, 0)
        self.check_record(state, done, MEGA_BURN, "persistent_effect_added")
        self.assertEqual(locks(done), [(H.SABRINAS_ALAKAZAM, 0, 0, state.players[0].active.card, 7, 9)])
        self.assertEqual(done.players[1].active.damage, 60)

    def test_next_own_turn_the_same_attack_cannot_be_copied(self):
        """次の自分の番（9 番）は「あわあわ」を選べない（「ゆびをふる」は使えて、「ドわすれ」は選べる）。その次の自分の番（11 番）は、また選べる。"""
        _, done = copied(TR33, POLIWAG, 0, TL)
        turn9 = next_own_turn(done)
        self.assertEqual(turn9.turn_number, 9)
        waiting = use(turn9, METRONOME)
        self.assertEqual((waiting.decision.kind, waiting.decision.options), ("select_attack", (1,)))
        self.assertIsNone(waiting.decision.context_value("unsupported_choices"))
        turn11 = next_own_turn(apply_kernel(turn9, EndTurn(0)))
        self.assertEqual(turn11.turn_number, 11)
        self.assertEqual(use(turn11, METRONOME).decision.options, (0, 1))
        audited(self, waiting)

    def test_without_other_attacks_the_old_stop_remains(self):
        """「メガバーン」のあと、相手のワザが「メガバーン」だけなら、次の自分の番の「ゆびをふる」は、選べるワザがない今までの停止（HC9）。"""
        _, done = copied(TR33, ALAKAZAM, 0)
        turn9 = next_own_turn(done)
        stops(self, turn9, UseAttack(0, METRONOME), "UNRESOLVED_COPIED_ATTACK")
        self.assertIsNotNone(use(next_own_turn(apply_kernel(turn9, EndTurn(0))), METRONOME))  # 11 番には、また写せる

    def test_every_preflight_mode_gives_the_same_result(self):
        for coin in (HD, TL):
            with self.subTest(coin=coin):
                waiting = use(clefairy(TR33), METRONOME)
                results = {snap(apply_kernel(with_coin_results(waiting, coin), ResolveDecision(0, waiting.decision.id, (0,)), preflight=mode)) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)

    def test_mirror_move_uses_the_same_convention(self):
        """ピジョンの「オウムがえし」で、前の相手の番に受けた「あわあわ」を出す（場面は UNSUPPORTED_MIRROR_MOVE_ATTACK）。次の自分の番に、また「あわあわ」を受けていても
        出せない（説明が書く条件をみたさない今までの停止）。"""
        for key in STRICT_SETS + (TR33,):
            state = under(board(mon(H.PIDGEOTTO, (W, W, W), evolved_from=H.PIDGEY), opponent=POLIWAG, current=1, turn=6), key)
            received = use(state, 0, HD)  # 6 番: 相手のニョロモの「あわあわ」（「おもて」。ニョロモは使えなくならない）
            with self.subTest(key=key):
                if key != TR33:
                    stops(self, received, UseAttack(0, MIRROR_MOVE), MIRROR_CODE)
                    continue
                done = use(received, MIRROR_MOVE, TL)
                [record] = records(done)
                self.assertEqual((record["scene"], record["code"], record["source"], record["copied"]), (MIRROR_CODE, MIRROR_CODE, f"{H.PIDGEOTTO}#1", BUBBLE))
                self.assertEqual(locks(done), [(H.MISTYS_POLIWAG, 0, 0, state.players[0].active.card, 7, 9)])
                audited(self, done)
                again = use(done, 0, HD)  # 8 番: もう一度「あわあわ」を受ける
                stops(self, again, UseAttack(0, MIRROR_MOVE), "UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS")


class OtherStopsTest(unittest.TestCase):
    def test_lock_on_another_attack_still_stops(self):
        """使えなくなるのが別のワザ（ワンリキーの「きあいいっぱつ」の「どつく」）は、TR33 でも未対応のまま。"""
        for key in (TR33, C.DEFAULT_SET):
            with self.subTest(key=key):
                waiting = use(clefairy(key, mon(MACHOP_ES2, (W, W))), METRONOME)
                self.assertIn(0, waiting.decision.context_value("unsupported_choices"))
                stops(self, waiting, ResolveDecision(0, waiting.decision.id, (0,)), COPY_CODE)

    def test_other_unsupported_elements_still_stop(self):
        """ほかの未対応の要素（ストライクの「つるぎのまい」）は、TR33 でも未対応のまま。"""
        waiting = use(clefairy(TR33, mon(H.SCYTHER, (W, W))), METRONOME)
        self.assertIn(0, waiting.decision.context_value("unsupported_choices"))
        stops(self, waiting, ResolveDecision(0, waiting.decision.id, (0,)), COPY_CODE)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr33(self):
        game = A.HostedGame(clefairy(TR33, ALAKAZAM).clone())
        self.assertEqual(game.submit(UseAttack(0, METRONOME), submitter=0).outcome, D.ACCEPTED)
        d = game.state.decision
        self.assertEqual(game.submit(ResolveDecision(0, d.id, (0,)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["copied"], MEGA_BURN)
        game = A.HostedGame(clefairy(C.DEFAULT_SET, ALAKAZAM).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, METRONOME), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_the_record_and_the_lock(self):
        _, done = copied(TR33, POLIWAG, 0, TL)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR33))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(locks(report.state), locks(done))
        self.assertEqual(use(next_own_turn(report.state), METRONOME).decision.options, (1,))


class AuditTest(unittest.TestCase):
    def done(self, coin=TL):
        return copied(TR33, POLIWAG, 0, coin)[1]

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for coin in (HD, TL):
            done = self.done(coin)
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_copied", lambda log, i: log[i].pop("copied")),
                                  ("other_copied", lambda log, i: log[i].update(copied=MEGA_BURN)), ("same_as_source", lambda log, i: log[i].update(copied=SOURCE)),
                                  ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")), ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=1)),
                                  ("other_source", lambda log, i: log[i].update(source=f"{H.CLEFAIRY}#0")),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_COPIED_ATTACK", code="UNRESOLVED_COPIED_ATTACK")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("no_copy", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "copy_attack"]),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("moved_after", lambda log, i: log.insert(i + 2, log.pop(i))),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(coin=coin, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])
        # 「おもて」でコインを消すと、すぐあとが番の終わり（「うら」は効果の記録が続くので、コインのある要素かはログから決めない）
        self.assertNotEqual(s2a_problems(self.tampered(self.done(HD), lambda log, i: log.pop(i + 1))), [])

    def test_copied_lock_needs_the_record(self):
        """逆向き: 写したワザで「使えない」の効果を与えた記録には、この規約の記録が要る（あわあわ・メガバーン）。"""
        for done in (self.done(), copied(TR33, ALAKAZAM, 0)[1]):
            self.assertNotEqual(s2a_problems(self.tampered(done, lambda log, i: log.pop(i))), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR32)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr33-v0.282.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr33-v0.282.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR33[0], 1, C.PINNED_SET_DIGESTS[TR33], len(C.SETS[TR33].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["paths"], convention.content["paths"])
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"lock_on_another_attack", "other_unsupported_elements", "no_other_attack", "mirror_move_locked"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR33@1", COPY_CODE, MIRROR_CODE, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも",
                     "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr33-v0.282.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
