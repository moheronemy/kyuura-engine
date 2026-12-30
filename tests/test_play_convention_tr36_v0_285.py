"""v0.285（docs/play-convention-tr36-v0.285.md）: 1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき（C34・C35）のプレイ用の続行規約
PC-DAMAGE-TRIGGERS-OWNER-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR36@1）。

利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち C34・C35: 「ダメージを受けたとき」の力は、持ち主のプレイヤーが順番を選ぶ）。
明示的に選んだ TR36 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない（C34・C35 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR35）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR36（監査の対局で出た 2 つの場面）:
  - エリカのハクリューの「ふぶき」（「おもて」）で、相手のバトル場のコクーン（［どくのたいえき］）とベンチのドガース 2 匹（［ぶんれつ］）がダメージを受ける
  - ピチューの「パチパチ」で、相手のバトル場とベンチのキョウのベトベトン（［だつりょくえき］）がダメージを受ける
  持ち主が、次に処理する効果を持つポケモンを選ぶ（決定 deferred_order）。効果の決定（［ぶんれつ］・［だつりょくえき］）をまたいでも、残りを続ける
- 境界: 効果が 1 つなら、1 つ前の集合・既定の集合と同じログ（記録なし）
- この規約で続けない場面（持ち主の違う効果）は、TR36 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・状態の確かめ・保存と復元・対戦の入口・合法手の入力
"""

from __future__ import annotations

import itertools
import json
import pathlib
import unittest
from dataclasses import replace

from kyuura_engine import ResolveDecision, UseAttack, check_invariants
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import legal_actions as L
from kyuura_engine import snapshot as S
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import DEFERRED_ORDER
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr34_v0_283 as T34
from tests import test_play_convention_tr35_v0_284 as T35
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR36, TR35 = ("CS-KYUURA-PLAY-TR36", 1), ("CS-KYUURA-PLAY-TR35", 1)
CONV_ID = "PC-DAMAGE-TRIGGERS-OWNER-ORDER"
C34 = "UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS"
STRICT_SETS = (C.DEFAULT_SET, TR35)
EXISTING_SET_DIGESTS = {**T35.EXISTING_SET_DIGESTS, TR35: "sha256:b48af277b525bfb47cd6ef8f4e8740ae958c58e70c15dfff3823dbcfa8f90bb6"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_ids"]
HD, TL = CoinSide.HEADS, CoinSide.TAILS
DRAGONAIR, DRATINI = "PMCG5-066", "PMCG5-063"  # エリカのハクリュー（ふぶき（無無無）30。コインの「おもて」なら相手の控え全員に 10、「うら」なら自分の控え全員に 10）
KAKUNA, WEEDLE = "ES1-005", "PMCG1-004"  # コクーン（［どくのたいえき］: 相手のワザでダメージを受けた時、ダメージを与えたポケモンをどく）
KOFFING = "ES2-003"  # ドガース（［ぶんれつ］: ワザによるダメージを受けた時、山札の「ドガース」をベンチに出せる）
PICHU = "neo1-042"  # ピチュー（パチパチ（無）。お互いの場の「特殊能力」を持つポケモン全員に 20）
MUK, GRIMER = "PMCG6-023", "PMCG6-007"  # キョウのベトベトン（［だつりょくえき］: コインの「おもて」なら、ダメージを与えたポケモンのエネルギーカードを 1 枚トラッシュ）
EFFECT_KINDS = ("poison_fluid", "bench_from_deck", "split_declined", "energy_drain", "energy_drain_failed", "discard_energy")


# ---------------------------------------------------------------- 盤面


def blizzard_board(key, coin=HD, *, them_active=None, them_bench=None, own_bench=None):
    """5 番。プレイヤー 0 のエリカのハクリューが「ふぶき」を使う。プレイヤー 1 のバトル場にコクーン、ベンチにドガース 2 匹（山札にドガース 2 枚）。"""
    state = build_test_state([
        {"active": {"card": DRAGONAIR, "evolved_from": [DRATINI], "energy": [H.FIRE] * 3}, "bench": own_bench if own_bench is not None else [H.MACHOP],
         "deck": [H.FIRE] * 10, "prizes": 3},
        {"active": them_active or {"card": KAKUNA, "evolved_from": [WEEDLE]}, "bench": them_bench if them_bench is not None else [KOFFING, KOFFING],
         "deck": [KOFFING, H.FIRE, H.FIRE, KOFFING], "prizes": 3},
    ], current_player=0, turn_number=5)
    return under(with_coin_results(state, coin), key)


def sparks_board(key, *coins):
    """5 番。プレイヤー 0 のピチュー（雷エネルギー 2 枚）が「パチパチ」を使う。プレイヤー 1 のバトル場とベンチにキョウのベトベトン。"""
    state = build_test_state([
        {"active": {"card": PICHU, "energy": [H.LIGHTNING] * 2}, "bench": [H.MACHOP], "deck": [H.FIRE] * 10, "prizes": 3},
        {"active": {"card": MUK, "evolved_from": [GRIMER]}, "bench": [{"card": MUK, "evolved_from": [GRIMER]}], "deck": [H.FIRE] * 4, "prizes": 3},
    ], current_player=0, turn_number=5)
    return under(with_coin_results(state, *coins) if coins else state, key)


def holders(state):
    """効果を持つポケモンの番号（バトル場・ベンチの順）。"""
    them = state.players[1]
    return [them.active.pokemon_id] + [p.pokemon_id for p in them.bench]


def play(state, order=None, mode=None):
    """ワザを使い、次に処理する効果の決定に ``order``（効果を持つポケモンの番号の並び）で答える。ほかの決定は最初の選べるもの。"""
    kw = {} if mode is None else {"preflight": mode}
    plan = list(order or ())
    state = apply_kernel(state, UseAttack(0, 0), **kw)
    while state.decision is not None:
        d = state.decision
        if d.kind == DEFERRED_ORDER:
            pick = next((p for p in plan if p in d.options), d.options[0])
            plan = [p for p in plan if p != pick]
            choices = (pick,)
        else:
            choices = (d.options[0],) if d.options else ()
        state = apply_kernel(state, ResolveDecision(d.player, d.id, choices), **kw)
    return state


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def effect_order(state, done):
    """効果の処理のログの、効果を持つポケモンの番号の並び（効果ごとに最初の記録だけ）。"""
    seen = []
    for e in done.log[len(state.log):]:
        if e["kind"] in EFFECT_KINDS and e.get("pokemon_id") not in seen:
            seen.append(e.get("pokemon_id"))
    return seen


def waiting(state):
    return apply_kernel(state, UseAttack(0, 0))


class RegistrationTest(unittest.TestCase):
    def test_tr36_set_members_and_digests(self):
        spec = C.SETS[TR36]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr35 = C.SETS[TR35]
        self.assertEqual(len(tr35.members), 54)
        self.assertEqual(spec.members, tr35.members + ((CONV_ID, 1),))  # TR35@1 の 54 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR36])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (C34,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-20", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if C34 in c.scenes], [(CONV_ID, 1), ("PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED", 1), ("PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON", 1),
                                                                                            ("PC-DAMAGE-TRIGGERS-EACH-DAMAGE", 1)])  # v0.368: TR77 で入れかえる規約。v0.570: TR168。v0.571: TR169

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr36(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(blizzard_board(key), C34), key)
        found = C.continuation_for(blizzard_board(TR36), C34)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), C34, C34))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        for key in STRICT_SETS:
            for mode in (None,) + tuple(PREFLIGHT_MODES):
                for label, board in (("blizzard", lambda k: blizzard_board(k)), ("sparks", lambda k: sparks_board(k, TL, TL))):
                    with self.subTest(key=key, mode=mode, board=label):
                        T34.stops(self, board(key), UseAttack(0, 0), C34, mode)


class AppliesTest(unittest.TestCase):
    def test_blizzard_every_order(self):
        """「ふぶき」: どくのたいえき・ぶんれつ・ぶんれつを、持ち主が選んだ順に処理する。［ぶんれつ］の決定のあとも、残りを続ける。"""
        for order in itertools.permutations(range(3)):
            with self.subTest(order=order):
                state = blizzard_board(TR36)
                ids = holders(state)
                chosen = [ids[i] for i in order]
                done = play(state, chosen)
                [record] = records(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, C34, C34))
                self.assertEqual((record["player"], record["source"], list(record["pokemon_ids"])), (1, f"{DRAGONAIR}#0", ids))
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual([k for k in kinds[:at] if k == "damage"], ["damage"] * 3)
                self.assertEqual(effect_order(state, done), chosen)
                self.assertTrue(done.players[0].active.conditions.poison)
                self.assertEqual(len(done.players[1].bench), 4)  # 山札のドガース 2 枚をベンチに出した
                audited(self, done)

    def test_sparks_every_order_and_coin(self):
        """「パチパチ」: 2 匹の［だつりょくえき］を、持ち主が選んだ順に処理する（コインは処理の順に投げる）。［だつりょくえき］の決定のあとも、残りを続ける。"""
        for coins in ((HD, HD), (HD, TL), (TL, HD), (TL, TL)):
            for first in (0, 1):
                with self.subTest(coins=coins, first=first):
                    state = sparks_board(TR36, *coins)
                    ids = holders(state)
                    chosen = [ids[first], ids[1 - first]]
                    done = play(state, chosen)
                    [record] = records(done)
                    self.assertEqual(list(record["pokemon_ids"]), ids)
                    flips = [(e["pokemon_id"], e["result"]) for e in done.log[len(state.log):] if e["kind"] == "coin_flip"]
                    self.assertEqual(flips, [(chosen[0], coins[0].value), (chosen[1], coins[1].value)])
                    self.assertEqual(len(done.players[0].active.energy), 2 - sum(c is HD for c in coins))
                    audited(self, done)

    def test_decision_offers_the_remaining_holders(self):
        state = blizzard_board(TR36)
        mid = waiting(state)
        d = mid.decision
        self.assertEqual((d.kind, d.player, d.options, d.min_choices, d.max_choices, d.resume), (DEFERRED_ORDER, 1, tuple(holders(state)), 1, 1, "attack"))
        self.assertEqual(dict(d.context_value("frame"))["ordering"], 1)
        self.assertEqual(check_invariants(mid), [])
        audited(self, mid)

    def test_every_preflight_mode_gives_the_same_result(self):
        for order in ((0, 1, 2), (2, 1, 0)):
            with self.subTest(order=order):
                ids = holders(blizzard_board(TR36))
                self.assertEqual(len({snap(play(blizzard_board(TR36), [ids[i] for i in order], mode)) for mode in PREFLIGHT_MODES}), 1)


class BoundaryTest(unittest.TestCase):
    def test_one_effect_has_the_same_log_as_the_previous_set(self):
        """境界: 効果が 1 つ（バトル場はワンリキー、ベンチはドガース 1 匹）なら、1 つ前の集合（TR35）・既定の集合と同じログで、記録はない。"""
        logs = []
        for key in (TR36, TR35, C.DEFAULT_SET):
            state = blizzard_board(key, them_active=H.MACHOP, them_bench=[KOFFING])
            logs.append([dict(e) for e in play(state).log])
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[0], logs[2])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])


class OtherStopsTest(unittest.TestCase):
    def test_other_owner_still_stops(self):
        """持ち主の違う効果（「うら」で自分のベンチのドガースもダメージを受け、相手のコクーンと同じ窓）は、TR36 でも止まる。"""
        T34.stops(self, blizzard_board(TR36, TL, own_bench=[KOFFING]), UseAttack(0, 0), C34)


class IntegrityTest(unittest.TestCase):
    def test_order_decision_needs_the_convention_and_matching_options(self):
        mid = waiting(blizzard_board(TR36))
        self.assertEqual(check_invariants(mid), [])
        strict = mid.clone()
        strict.conventions = C.registered_identity(TR35)
        self.assertNotEqual(check_invariants(strict), [])
        for label, change in (("options", lambda d: replace(d, options=d.options[:2])), ("max", lambda d: replace(d, max_choices=2)),
                              ("min", lambda d: replace(d, min_choices=0)), ("player", lambda d: replace(d, player=0)),
                              ("no_boundary", lambda d: replace(d, context=tuple((k, v) for k, v in d.context if k != "boundary")))):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = change(bad.decision)
                self.assertNotEqual(check_invariants(bad), [])


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr36(self):
        game = A.HostedGame(blizzard_board(TR36).clone())
        self.assertEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        game = A.HostedGame(blizzard_board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 0), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_the_record_and_the_waiting_decision(self):
        state = blizzard_board(TR36)
        ids = holders(state)
        mid = waiting(state)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(mid)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR36))
        self.assertEqual(snap(report.state), snap(mid))
        self.assertEqual(snap(play_from(report.state, [ids[2], ids[0], ids[1]])), snap(play_from(mid, [ids[2], ids[0], ids[1]])))

    def test_legal_actions_offer_the_holders(self):
        state = blizzard_board(TR36)
        host = L.ActionHost.from_state(waiting(state))
        session = host.session(1)
        listed = session.candidates()
        [candidate] = listed["candidates"]
        inputs = session.inputs(listed["game"], listed["revision"], candidate["id"])
        [stage] = inputs["stages"]
        self.assertEqual((stage["decision_kind"], stage["meaning"], stage["count"]), (DEFERRED_ORDER, "pokemon", {"min": 1, "max": 1}))
        self.assertEqual(len(stage["options"]), 3)


def play_from(state, order):
    plan = list(order)
    while state.decision is not None:
        d = state.decision
        if d.kind == DEFERRED_ORDER:
            pick = next((p for p in plan if p in d.options), d.options[0])
            plan = [p for p in plan if p != pick]
            choices = (pick,)
        else:
            choices = (d.options[0],) if d.options else ()
        state = apply_kernel(state, ResolveDecision(d.player, d.id, choices))
    return state


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for label_board, done in (("blizzard", play(blizzard_board(TR36))), ("sparks", play(sparks_board(TR36, HD, TL)))):
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("extra_field", lambda log, i: log[i].update(amount=1)), ("missing_ids", lambda log, i: log[i].pop("pokemon_ids")),
                                  ("one_id", lambda log, i: log[i].update(pokemon_ids=log[i]["pokemon_ids"][:1])),
                                  ("same_id", lambda log, i: log[i].update(pokemon_ids=[log[i]["pokemon_ids"][0]] * 2)),
                                  ("wrong_ids", lambda log, i: log[i].update(pokemon_ids=[98, 99])),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=0)),
                                  ("other_source", lambda log, i: log[i].update(source=f"{KAKUNA}#0")),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_TRANSPARENCY_COIN_ORDER", code="UNRESOLVED_TRANSPARENCY_COIN_ORDER")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("no_damage", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "damage"]),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(board=label_board, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = play(blizzard_board(TR36))
        done.conventions = C.registered_identity(TR35)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = play(blizzard_board(TR36))
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr36-v0.285.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr36-v0.285.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR36[0], 1, C.PINNED_SET_DIGESTS[TR36], len(C.SETS[TR36].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"other_owner", "same_holder", "earlier_window", "child_frame", "contract_window"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR36@1", C34, data["convention"]["digest"], data["set"]["digest"], "2026-12-20", "公式の裁定でも", "実装の読み方",
                     DEFERRED_ORDER):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr36-v0.285.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
