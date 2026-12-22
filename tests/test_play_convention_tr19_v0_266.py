"""v0.266（docs/play-convention-tr19-v0.266.md）: ピジョンの「オウムがえし」で出すワザに必要なエネルギー（MM2）のプレイ用の続行規約
PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1（開発用の集合 CS-KYUURA-PLAY-TR19@1）。

利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D13 の案 A: 写すワザのエネルギー・条件は求めない）のうち、エネルギーの部分。明示的に選んだ
TR19 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（MM2 の停止コードは厳密側・既存の集合で active のまま）。説明が書く条件をみたさないときは、TR19 でも
今までどおり止まる（みたさない条件のあとの処理が決まっていない）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR18）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR19: 出すワザに必要なエネルギーを払えなくても出せる（コインは新しく投げる）。払えるときは既定の集合と同じログ。条件をみたさないときは TR19 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_history_attacks_v0_62 as M
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr18_v0_265 as T18
from tests.helpers import CoinSide, apply_kernel
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR19, TR18 = ("CS-KYUURA-PLAY-TR19", 1), ("CS-KYUURA-PLAY-TR18", 1)
CONV_ID = "PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED"
MM2 = "UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS"
STRICT_SETS = (C.DEFAULT_SET, TR18)
EXISTING_SET_DIGESTS = {**T18.EXISTING_SET_DIGESTS, TR18: "sha256:c8c84cc30e3ae6bf4374c27e451415e3e93b514a7e032436b66671b88bf07fc6"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
G, F, W, FIRE = M.G, M.F, H.WATER, H.FIRE
HEADS, TAILS = CoinSide.HEADS, CoinSide.TAILS
MIRROR_MOVE = 1  # ピジョン（PMCG1-066）の「オウムがえし」
SOURCE = f"{M.PIDGEOTTO}#{MIRROR_MOVE}"


# ---------------------------------------------------------------- 盤面（前の相手の番にワザを受けた、ピジョンの番）


def received(key, opponent, index, *coins, energy=(G, G, G)):
    state = under(M.table(M.pidgeotto(energy), opponent_active=opponent, current=1, turn=M.TURN - 1), key)
    return M.act(state, UseAttack(1, index), *coins)


def energy_short(key, energy=(G, G, G)):
    """パウワウの「ずつき」（水。10）を受けた。草のエネルギーのピジョンは、必要なエネルギーを払えない（既定の集合では MM2）。"""
    return received(key, M.mon(H.SEEL, (W,)), 0, energy=energy)


def with_coin(key):
    """ロコンの「あやしいひかり」（炎炎。10。コインが「おもて」ならこんらん）を受けた（受けたときのコインは「うら」）。"""
    return received(key, M.mon(H.VULPIX, (FIRE, FIRE)), 0, TAILS)


def condition_not_met(key):
    """タケシのダグトリオの「ドリルホール」（前の自分の番に「あながくれ」を使っていた時だけ使える）を受けた。ピジョンは「あながくれ」を使っていない。"""
    state = under(M.table(M.pidgeotto(), opponent_active=M.dugtrio(), current=1, turn=M.TURN - 1), key)
    for command in (EndTurn(1), EndTurn(0), UseAttack(1, 0), EndTurn(0), UseAttack(1, 1)):
        state = M.act(state, command)
    return state


def use(state, *coins, mode=None):
    if coins:
        state = H.with_coin_results(state, *coins)
    return apply_kernel(state, UseAttack(0, MIRROR_MOVE)) if mode is None else apply_kernel(state, UseAttack(0, MIRROR_MOVE), preflight=mode)


def records(before, after):
    return [e for e in after.log[len(before.log):] if e["kind"] == "convention_applied"]


class RegistrationTest(unittest.TestCase):
    def test_tr19_set_members_and_digests(self):
        spec = C.SETS[TR19]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr18 = C.SETS[TR18]
        self.assertEqual(len(tr18.members), 37)
        self.assertEqual(spec.members, tr18.members + ((CONV_ID, 1),))  # TR18@1 の 37 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR19])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (MM2,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_id"])
        self.assertIn("2026-12-17", convention.content["adoption"])
        self.assertIn("条件をみたさないときには当てない", convention.content["applies_when"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if MM2 in c.scenes], [(CONV_ID, 1), ("PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED", 1)])  # v0.364: TR73 で入れかえる規約

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr19(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(energy_short(key), MM2), key)
        found = C.continuation_for(energy_short(TR19), MM2)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), MM2, MM2))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop(self):
        for key in STRICT_SETS:
            for name, board in (("energy_short", energy_short), ("with_coin", with_coin), ("condition_not_met", condition_not_met)):
                with self.subTest(key=key, board=name):
                    state = board(key)
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            use(state, mode=mode)
                        self.assertEqual(raised.exception.code, MM2)
                    self.assertEqual(snap(state), before)


class EnergyNotRequiredTest(unittest.TestCase):
    def check(self, state, done):
        (record,) = records(state, done)
        self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, MM2, MM2))
        self.assertEqual((record["player"], record["source"], record["pokemon_id"]), (0, SOURCE, state.players[0].active.pokemon_id))
        audited(self, done)

    def test_energy_short_attack_is_used(self):
        state = energy_short(TR19)
        done = use(state)
        self.assertEqual(new_kinds(state, done)[:4], ["attack", "convention_applied", "copy_attack", "damage"])
        self.check(state, done)
        copy = next(e for e in done.log[len(state.log):] if e["kind"] == "copy_attack")
        self.assertEqual((copy["copied"], copy["effect"], copy["received_turn"]), (f"{H.SEEL}#0", SOURCE, M.TURN - 1))
        self.assertEqual(done.players[1].active.damage, 10)
        self.assertEqual(len(done.players[0].active.energy), 3)  # エネルギーはトラッシュしない
        self.assertEqual(done.current_player, 1)

    def test_coins_are_flipped_anew(self):
        """受けたときのコイン（「うら」）を使わない。出すときに新しく投げる。"""
        for coin, confused in ((HEADS, True), (TAILS, False)):
            with self.subTest(coin=coin):
                state = with_coin(TR19)
                done = use(state, coin)
                self.assertEqual(new_kinds(state, done)[:3], ["attack", "convention_applied", "copy_attack"])
                self.check(state, done)
                self.assertEqual(done.players[1].active.conditions.confused, confused)
                self.assertEqual(done.players[1].active.damage, 10)

    def test_payable_attack_is_the_same_as_the_default_set(self):
        """出すワザに必要なエネルギーを払えるときは、規約の記録がなく、既定の集合と同じログ。"""
        logs = []
        for key in (TR19, C.DEFAULT_SET):
            state = energy_short(key, energy=(W, G, G))
            done = use(state)
            self.assertEqual(records(state, done), [])
            self.assertEqual(done.players[1].active.damage, 10)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])

    def test_condition_not_met_still_stops(self):
        """出すワザの説明が書く条件をみたさないときは、TR19 でも MM2 で止まる（エネルギーを払えるかによらない）。"""
        state = condition_not_met(TR19)
        before = snap(state)
        for mode in PREFLIGHT_MODES:
            with self.assertRaises(UnsupportedError) as raised:
                use(state, mode=mode)
            self.assertEqual(raised.exception.code, MM2)
        self.assertEqual(snap(state), before)

    def test_no_received_attack_is_unchanged(self):
        logs = []
        for key in (TR19, C.DEFAULT_SET):
            state = under(M.table(M.pidgeotto()), key)
            done = use(state)
            self.assertIn("mirror_move_none", new_kinds(state, done))
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])

    def test_every_preflight_mode_gives_the_same_result(self):
        self.assertEqual(len({snap(use(energy_short(TR19), mode=mode)) for mode in PREFLIGHT_MODES}), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr19(self):
        game = A.HostedGame(energy_short(TR19).clone())
        self.assertEqual(game.submit(UseAttack(0, MIRROR_MOVE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual([e["source"] for e in game.state.log if e["kind"] == "convention_applied"], [SOURCE])
        game = A.HostedGame(energy_short(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, MIRROR_MOVE), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = energy_short(TR19)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR19))
        self.assertEqual(snap(use(report.state)), snap(use(state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return use(energy_short(TR19))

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
        for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("bad_pokemon", lambda log, i: log[i].update(pokemon_id="1")), ("other_pokemon", lambda log, i: log[i].update(pokemon_id=9)),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source=M.PIDGEOTTO)),
                              ("other_attack", lambda log, i: log[i].update(source=f"{M.PIDGEOTTO}#0")),
                              ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                              ("no_declaration", lambda log, i: log.pop(i - 1)),
                              ("no_copy", lambda log, i: log.pop(i + 1)),
                              ("after_the_copy", lambda log, i: log.insert(i + 1, log.pop(i))),
                              ("older_received_turn", lambda log, i: log[i + 1].update(received_turn=log[i + 1]["received_turn"] - 2))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR18)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_id"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr19-v0.266.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr19-v0.266.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR19[0], 1, C.PINNED_SET_DIGESTS[TR19], len(C.SETS[TR19].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["scene"] for s in data["scenes"]}, {"energy_short", "energy_short_with_coin", "condition_not_met", "payable"})
        self.assertEqual(data["decision"]["not_covered"], ["出すワザの説明が書く条件をみたさないとき（TR19 でも MM2 で止まる）"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR19@1", MM2, data["convention"]["digest"], data["set"]["digest"], "2026-12-17", "公式の裁定でも", "実装の読み方",
                     "入れていないもの"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr19-v0.266.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
