"""v0.283（docs/play-convention-tr34-v0.283.md）: 1 つのワザで 2 匹以上の「とうめい」を持つポケモンがダメージ・効果を受けるとき（T27）のプレイ用の続行規約
PC-TRANSPARENCY-COIN-BOARD-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR34@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち T27: コインは、バトル場 → ベンチの並びの順に投げる）。
明示的に選んだ TR34 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（T27 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR33）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR34: わるいマグカルゴの「かえんだん」で、バトル場とベンチのゴースト（［とうめい］）がダメージを受ける（監査の対局で出た場面）。バトル場 → ベンチの順にコインを投げる
- 境界: ［とうめい］が 1 匹なら、1 つ前の集合・既定の集合と同じログ（記録なし）
- この規約で続けない場面（処理の順が並びの順と違う・持ち主の違うポケモン）は、TR34 でも止まる（解決の基盤を直接呼ぶ）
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
from kyuura_engine.coins import CoinSide
from kyuura_engine.effects import DAMAGE_ELEMENT, attack_reaches
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES, open_attack
from kyuura_engine.resolution.questions import OpenQuestion
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr33_v0_282 as T33
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR34, TR33 = ("CS-KYUURA-PLAY-TR34", 1), ("CS-KYUURA-PLAY-TR33", 1)
CONV_ID = "PC-TRANSPARENCY-COIN-BOARD-ORDER"
T27 = "UNRESOLVED_TRANSPARENCY_COIN_ORDER"
STRICT_SETS = (C.DEFAULT_SET, TR33)
EXISTING_SET_DIGESTS = {**T33.EXISTING_SET_DIGESTS, TR33: "sha256:54fc6062a1c7b62bd16f0bee5cf16c3705b900b3a1b1c707996e4d38fe4c870f"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "target_owner", "target", "pokemon_ids"]
HD, TL = CoinSide.HEADS, CoinSide.TAILS
MAGCARGO, SLUGMA = "neo4-023", "neo4-017"  # わるいマグカルゴ（かえんだん（炎炎）20。のぞむなら炎エネルギーをトラッシュし、相手の控えに 20）
HAUNTER, GASTLY = "PMCG3-030", "PMCG3-029"  # ゴースト（［とうめい］: ワザによるダメージや効果を受ける時、コインを投げて「おもて」なら受けない）
FLAME_BALL = f"{MAGCARGO}#0"
COINS = ((HD, HD), (HD, TL), (TL, HD), (TL, TL))


# ---------------------------------------------------------------- 盤面


def haunter():
    return {"card": HAUNTER, "energy": [], "evolved_from": [GASTLY]}


def flame_board(key, *coins, bench=None):
    """5 番。プレイヤー 0 のわるいマグカルゴが「かえんだん」を使う。プレイヤー 1 のバトル場とベンチにゴースト。"""
    state = build_test_state([{"active": {"card": MAGCARGO, "energy": [H.FIRE] * 4, "evolved_from": [SLUGMA]}, "bench": [H.RATTATA], "deck": [H.FIRE] * 10, "prizes": 3},
                              {"active": haunter(), "bench": bench if bench is not None else [haunter()], "deck": [H.FIRE] * 10, "prizes": 3}],
                             turn_number=5, current_player=0)
    return under(with_coin_results(state, *coins) if coins else state, key)


def play(state, mode=None):
    """「かえんだん」を使い、炎エネルギーをトラッシュして、控えのポケモン（1 匹目）を選ぶ。"""
    kw = {} if mode is None else {"preflight": mode}
    state = apply_kernel(state, UseAttack(0, 0), **kw)
    while state.decision is not None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)), **kw)
    return state


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr34_set_members_and_digests(self):
        spec = C.SETS[TR34]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr33 = C.SETS[TR33]
        self.assertEqual(len(tr33.members), 52)
        self.assertEqual(spec.members, tr33.members + ((CONV_ID, 1),))  # TR33@1 の 52 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR34])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (T27,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if T27 in c.scenes], [(CONV_ID, 1), ("PC-TRANSPARENCY-COIN-RECEIVING-ORDER", 1)])  # v0.362: TR71 で入れかえる規約

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr34(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(flame_board(key), T27), key)
        found = C.continuation_for(flame_board(TR34), T27)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), T27, T27))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    stops(self, flame_board(key), UseAttack(0, 0), T27, mode)


class AppliesTest(unittest.TestCase):
    def test_coins_in_board_order(self):
        """バトル場のゴースト → ベンチのゴーストの順にコインを投げ、「おもて」なら受けない。規約の記録は、ベンチのゴーストのコインの前。"""
        for coins in COINS:
            with self.subTest(coins=coins):
                state = flame_board(TR34, *coins)
                done = play(state)
                active, bench = state.players[1].active, state.players[1].bench[0]
                [record] = records(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, T27, T27))
                self.assertEqual((record["player"], record["source"], record["target_owner"], record["target"], list(record["pokemon_ids"])),
                                 (0, FLAME_BALL, 1, bench.pokemon_id, [active.pokemon_id]))
                checks = [e for e in done.log[len(state.log):] if e["kind"] == "evade_check"]
                self.assertEqual([(e["pokemon_id"], e["result"]) for e in checks], [(active.pokemon_id, coins[0].value), (bench.pokemon_id, coins[1].value)])
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual(kinds[at:at + 3], ["convention_applied", "coin_flip", "evade_check"])
                self.assertEqual([done.players[1].active.damage, done.players[1].bench[0].damage], [0 if c is HD else 20 for c in coins])
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for coins in COINS:
            with self.subTest(coins=coins):
                self.assertEqual(len({snap(play(flame_board(TR34, *coins), mode)) for mode in PREFLIGHT_MODES}), 1)


class BoundaryTest(unittest.TestCase):
    def test_one_haunter_has_the_same_log_as_the_previous_set(self):
        """境界: ［とうめい］が 1 匹（ベンチはコラッタ）なら、1 つ前の集合（TR33）・既定の集合と同じログで、記録はない。"""
        for coin in (HD, TL):
            with self.subTest(coin=coin):
                logs = [[dict(e) for e in play(flame_board(key, coin, bench=[H.RATTATA])).log] for key in (TR34, TR33, C.DEFAULT_SET)]
                self.assertEqual(logs[0], logs[1])
                self.assertEqual(logs[0], logs[2])
                self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class OtherStopsTest(unittest.TestCase):
    """解決の基盤（``attack_reaches``）を直接呼ぶ（対応カードのワザでは起こらない処理の順）。"""

    def board(self, key):
        return under(build_test_state([{"active": {"card": H.RATTATA, "energy": [H.FIRE]}, "bench": [haunter()]},
                                       {"active": haunter(), "bench": [haunter(), haunter()]}], turn_number=5), key)

    def test_board_order_continues(self):
        state = with_coin_results(self.board(TR34), TL, TL, TL)
        use = open_attack(state, 0)
        them = state.players[1]
        for pokemon in (them.active, them.bench[0], them.bench[1]):
            self.assertTrue(attack_reaches(state, use, 1, pokemon, DAMAGE_ELEMENT, amount=20))
        self.assertEqual([list(e["pokemon_ids"]) for e in records(state)], [[them.active.pokemon_id], [them.active.pokemon_id, them.bench[0].pokemon_id]])

    def test_other_order_still_stops(self):
        """ベンチ → バトル場・ベンチの後ろ → 前の順は、TR34 でも T27 で止まる。"""
        for first, second in (("bench0", "active"), ("bench1", "bench0")):
            with self.subTest(order=(first, second)):
                state = with_coin_results(self.board(TR34), TL, TL)
                use = open_attack(state, 0)
                them = state.players[1]
                where = {"active": them.active, "bench0": them.bench[0], "bench1": them.bench[1]}
                attack_reaches(state, use, 1, where[first], DAMAGE_ELEMENT, amount=20)
                with self.assertRaises(OpenQuestion) as caught:
                    attack_reaches(state, use, 1, where[second], DAMAGE_ELEMENT, amount=20)
                self.assertEqual(caught.exception.key, "multiple_evasion")
                self.assertEqual(records(state), [])

    def test_other_owner_still_stops(self):
        """持ち主の違うポケモン（自分のベンチのゴースト）は、TR34 でも T27 で止まる。"""
        state = with_coin_results(self.board(TR34), TL, TL)
        use = open_attack(state, 0)
        attack_reaches(state, use, 1, state.players[1].active, DAMAGE_ELEMENT, amount=20)
        with self.assertRaises(OpenQuestion):
            attack_reaches(state, use, 0, state.players[0].bench[0], DAMAGE_ELEMENT, amount=20)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr34(self):
        game = A.HostedGame(flame_board(TR34, TL, TL).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(flame_board(C.DEFAULT_SET, TL, TL).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_record(self):
        done = play(flame_board(TR34, TL, HD))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR34))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(len(records(report.state)), 1)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for coins in COINS:
            done = play(flame_board(TR34, *coins))
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_earlier", lambda log, i: log[i].pop("pokemon_ids")),
                                  ("empty_earlier", lambda log, i: log[i].update(pokemon_ids=[])),
                                  ("wrong_earlier", lambda log, i: log[i].update(pokemon_ids=[99])),
                                  ("target_in_earlier", lambda log, i: log[i].update(pokemon_ids=[*log[i]["pokemon_ids"], log[i]["target"]])),
                                  ("missing_target", lambda log, i: log[i].pop("target")), ("other_target", lambda log, i: log[i].update(target=99)),
                                  ("bad_owner", lambda log, i: log[i].update(target_owner=2)), ("other_owner", lambda log, i: log[i].update(target_owner=0)),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=1)),
                                  ("other_source", lambda log, i: log[i].update(source=f"{HAUNTER}#0")),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_DARK_PULSE_TIMING", code="UNRESOLVED_DARK_PULSE_TIMING")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("no_coin", lambda log, i: log.pop(i + 1)), ("no_check", lambda log, i: log.pop(i + 2)),
                                  ("check_differs", lambda log, i: log[i + 2].update(result="tails" if log[i + 2]["result"] == "heads" else "heads")),
                                  ("removed", lambda log, i: log.pop(i)), ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(coins=coins, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = play(flame_board(TR34, TL, TL))
        done.conventions = C.registered_identity(TR33)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = play(flame_board(TR34, TL, TL))
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr34-v0.283.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr34-v0.283.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR34[0], 1, C.PINNED_SET_DIGESTS[TR34], len(C.SETS[TR34].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"other_order", "other_owner"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR34@1", T27, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr34-v0.283.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
