"""v0.276（docs/play-convention-tr29-v0.276.md）: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき（DR13）の
プレイ用の続行規約 PC-ENERGY-DRAIN-NO-ENERGY-COIN@1（開発用の集合 CS-KYUURA-PLAY-TR29@1）。

利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E7 の案 A: コインは投げ、結果は使わない）。
明示的に選んだ TR29 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（DR13 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR28）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR29: 止めずに、持ち主がコインを 1 回投げ、「おもて」でも「うら」でも何もトラッシュせず、決定も出さない
- 境界: エネルギーカードがついている場面は、1 つ前の集合と同じログ（記録なし）
- この規約で続けない場面（DR8・［KEEP］もはたらく）は TR29 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr28_v0_275 as T28
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR29, TR28 = ("CS-KYUURA-PLAY-TR29", 1), ("CS-KYUURA-PLAY-TR28", 1)
CONV_ID = "PC-ENERGY-DRAIN-NO-ENERGY-COIN"
DR13, DR8 = "UNRESOLVED_ENERGY_DRAIN_NO_ENERGY", "UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT"
STRICT_SETS = (C.DEFAULT_SET, TR28)
EXISTING_SET_DIGESTS = {**T28.EXISTING_SET_DIGESTS, TR28: "sha256:770b01cdfa04070d416276419aa38058280a0616da7ac3ed73b73525db332e15"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "target_owner", "target"]
TURN = 6
MUK_POWER = f"{H.KOGAS_MUK}@power0"
UNOWN_K, UNOWN_B = "neo3-030", "neo3-032"  # アンノーンK（［KEEP］）・アンノーンB（HP 50。ヘドロのうずの 40 できぜつしない）
USE = UseAttack(1, 0)  # プレイヤー 1 のキョウのベトベトンの「ヘドロのうず」


# ---------------------------------------------------------------- 盤面


def board(key, *, coin=H.H, holder=None, holder_bench=()):
    """プレイヤー 1 のキョウのベトベトンがワザを使い、プレイヤー 0 の対戦ポケモン（前の番のワザの効果で、受けたダメージを返す。エネルギーカードなし）にダメージを与える。
    返すダメージをベトベトンが受けるので、［だつりょくえき］がはたらく。ダメージを与えたポケモンは、返す効果を持つプレイヤー 0 の対戦ポケモン。"""
    state = build_test_state([{"active": dict(holder or {"card": H.ROCKETS_MOLTRES, "retaliation": 5}), "bench": list(holder_bench), "deck": [H.FIRE] * 10},
                              {"active": {"card": H.KOGAS_MUK, "evolved_from": H.KOGAS_GRIMER, "energy": [H.GRASS] * 3}, "deck": [H.FIRE] * 10}],
                             turn_number=TURN, current_player=1)
    return under(with_coin_results(state, *[coin] * 4), key)


def finish(state):
    while state.decision is not None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, d.options[:1]))
    return state


def played(key=TR29, **kw):
    state = board(key, **kw)
    return state, apply_kernel(state, USE)


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr29_set_members_and_digests(self):
        spec = C.SETS[TR29]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr28 = C.SETS[TR28]
        self.assertEqual(len(tr28.members), 46)
        self.assertEqual(spec.members, tr28.members + ((CONV_ID, 1),))  # TR28@1 の 46 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR29])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (DR13,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-19", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if DR13 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr29(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board(key), DR13), key)
        found = C.continuation_for(board(TR29), DR13)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), DR13, DR13))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                stops(self, board(key), USE, DR13)
                for mode in PREFLIGHT_MODES:
                    stops(self, board(key), USE, DR13, mode)


class AppliesTest(unittest.TestCase):
    def test_coin_is_flipped_and_nothing_is_discarded(self):
        """「おもて」でも「うら」でも、コインを 1 回投げて判定の記録を書き、決定を出さず、何もトラッシュしない。ワザの続きは今までどおり。"""
        for coin in (H.H, H.T):
            with self.subTest(coin=coin):
                state, done = played(coin=coin)
                muk, holder = state.players[1].active.pokemon_id, state.players[0].active.pokemon_id
                self.assertIsNone(done.decision)
                found = records(done)
                self.assertEqual(len(found), 1)
                record = found[0]
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, DR13, DR13))
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target_owner"], record["target"]), (1, MUK_POWER, muk, 0, holder))
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual(kinds[at:at + 3], ["convention_applied", "coin_flip", "energy_drain_check"])
                self.assertNotIn("energy_drain_discard", kinds)
                flips = [e for e in done.log[len(state.log):] if e["kind"] == "coin_flip"]
                self.assertEqual([(e["player"], e["source"], e["effect"], e["count"], e["result"]) for e in flips], [(1, "power", MUK_POWER, 1, coin.value)])
                check = next(e for e in done.log if e["kind"] == "energy_drain_check")
                self.assertEqual((check["result"], check["attacker_pokemon_id"]), (coin.value, holder))
                self.assertEqual(done.players[0].discard, state.players[0].discard)
                self.assertEqual(done.players[0].active.damage, 40)  # ヘドロのうずの 40
                self.assertEqual(done.players[1].active.damage, 10)  # 返すダメージ
                self.assertEqual(len(done.players[1].active.energy), 3)
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for coin in (H.H, H.T):
            with self.subTest(coin=coin):
                results = {snap(apply_kernel(board(TR29, coin=coin), USE, preflight=mode)) for mode in PREFLIGHT_MODES}
                self.assertEqual(len(results), 1)


class BoundaryTest(unittest.TestCase):
    def test_with_energy_attached_the_log_is_the_same_as_the_previous_set(self):
        """境界: ダメージを与えたポケモンにエネルギーカードがついている（止まらない場面）なら、1 つ前の集合（TR28）・既定の集合と同じログで、記録はない。"""
        holder = {"card": H.ROCKETS_MOLTRES, "retaliation": 5, "energy": [H.FIRE, H.FIRE]}
        for coin in (H.H, H.T):
            with self.subTest(coin=coin):
                logs = [[dict(e) for e in finish(played(key, coin=coin, holder=holder)[1]).log] for key in (TR29, TR28, C.DEFAULT_SET)]
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
                self.assertEqual("energy_drain_discard" in [e["kind"] for e in logs[0]], coin is H.H)


class OtherStopsTest(unittest.TestCase):
    def test_knocked_out_source_still_stops(self):
        """ダメージを与えたポケモンがすでに HP 以上（DR8）は、TR29 でも止める（エネルギーカードがなくても、DR8 の確かめが先）。"""
        for energy in ([], [H.FIRE]):
            for key in (TR29, C.DEFAULT_SET):
                with self.subTest(energy=energy, key=key):
                    stops(self, board(key, holder={"card": H.ROCKETS_MOLTRES, "retaliation": 5, "damage": 30, "energy": energy}), USE, DR8)

    def test_keep_on_the_source_still_stops(self):
        """ダメージを与えたアンノーンに［KEEP］がはたらき、エネルギーカードもついていない場面は、この規約では続けない（TR29 でも DR13 で止める）。隣: ［KEEP］がなければ続ける。"""
        holder = {"card": UNOWN_B, "retaliation": 5}
        for key in (TR29, C.DEFAULT_SET):
            with self.subTest(key=key):
                stops(self, board(key, holder=holder, holder_bench=[UNOWN_K]), USE, DR13)
        state, done = played(holder=holder, holder_bench=[H.RATTATA])
        self.assertEqual(len(records(done)), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr29(self):
        game = A.HostedGame(board(TR29).clone())
        self.assertEqual(game.submit(USE, submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["source"], MUK_POWER)
        game = A.HostedGame(board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(USE, submitter=1).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_record(self):
        done = played()[1]
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR29))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(len(records(report.state)), 1)


class AuditTest(unittest.TestCase):
    def done(self, coin=H.H):
        return played(coin=coin)[1]

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for coin in (H.H, H.T):
            done = self.done(coin)
            self.assertEqual(s2a_problems(done), [])
            other = "tails" if coin is H.H else "heads"
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                  ("missing_owner", lambda log, i: log[i].pop("target_owner")), ("bad_owner", lambda log, i: log[i].update(target_owner=2)),
                                  ("missing_target", lambda log, i: log[i].pop("target")), ("other_target", lambda log, i: log[i].update(target=99)),
                                  ("same_target", lambda log, i: log[i].update(target=log[i]["pokemon_id"])),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=0)),
                                  ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("attack_key", lambda log, i: log[i].update(source=f"{H.KOGAS_MUK}#0")),
                                  ("other_power", lambda log, i: log[i].update(source=f"{H.KOGAS_MUK}@power1")),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("no_coin", lambda log, i: log.pop(i + 1)), ("no_check", lambda log, i: log.pop(i + 2)),
                                  ("other_result", lambda log, i: log[i + 2].update(result=other)),
                                  ("discard_after", lambda log, i: log.insert(i + 3, {"kind": "energy_drain_discard", "turn": log[i]["turn"], "player": 1,
                                                                                         "pokemon_id": log[i]["pokemon_id"], "power": MUK_POWER, "attacker": 0,
                                                                                         "attacker_pokemon_id": log[i]["target"], "card": 0})),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(coin=coin, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR28)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr29-v0.276.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr29-v0.276.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR29[0], 1, C.PINNED_SET_DIGESTS[TR29], len(C.SETS[TR29].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["coin"] for s in data["scenes"]}, {"heads", "tails"})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"source_knocked_out", "keep_on_source", "multiple_damage_triggers"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR29@1", DR13, data["convention"]["digest"], data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.272.md"):
            self.assertIn("play-convention-tr29-v0.276.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
