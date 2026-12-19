"""v0.277（docs/play-convention-tr30-v0.277.md）: 「じごくのほのお」でトラッシュする悪エネルギーの「+10」（DK1）の
プレイ用の続行規約 PC-DISCARDED-ENERGY-BONUS-APPLIES@1（開発用の集合 CS-KYUURA-PLAY-TR30@1）。

利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E8 の案 A: トラッシュする悪エネルギーの「+10」も、このワザのダメージに当てはめる）。
明示的に選んだ TR30 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（DK1 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR29）は今のまま止まる（状態・ログ・乱数は変わらない）
- TR30: 止めずに、説明どおりトラッシュし、トラッシュした悪エネルギーの「+10」を 5 段階（弱点の計算のあと）で当てはめる。残っている悪エネルギーの「+10」は今までどおり
- 決定をまたいでも（受けるポケモンの［シェルアーマー］の決定）、当てはめる値は同じ
- 境界: 悪エネルギーカードがついていない・相手がダメージを受けない場面は、1 つ前の集合と同じログ（記録なし）
- この規約で続けない場面（ワザが使われた時の特殊状態で決める特殊能力が場にある）は TR30 でも止まる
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
from tests import test_play_convention_tr29_v0_276 as T29
from tests.helpers import apply_kernel, build_test_state
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR30, TR29 = ("CS-KYUURA-PLAY-TR30", 1), ("CS-KYUURA-PLAY-TR29", 1)
CONV_ID = "PC-DISCARDED-ENERGY-BONUS-APPLIES"
DK1 = "UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS"
STRICT_SETS = (C.DEFAULT_SET, TR29)
EXISTING_SET_DIGESTS = {**T29.EXISTING_SET_DIGESTS, TR29: "sha256:b3dff3c97d1a870ed6700136596832be8816c49af846ee4f141935f85aaa9cbd"}
under, snap, audited, new_kinds = T11.under, T11.snap, T11.audited, T11.new_kinds
FIELDS = ["player", "source", "pokemon_id", "target", "card", "amount"]
TURN = 5
HOUNDOOM, HOUNDOUR, DARK = "neo4-229", "neo2-012", H.DARKNESS_ENERGY_NEO1  # わるいヘルガー（炎。じごくのほのおは位置 1。30+）・デルビル・悪エネルギー
MISTYS_CLOYSTER, MISTYS_SHELLDER = "GD2-007", "GD2-006"  # カスミのパルシェン（［シェルアーマー］: ワザのダメージを受けるたびに使うかを選ぶ）
ATTACK = f"{HOUNDOOM}#1"
USE = UseAttack(0, 1)  # プレイヤー 0 のわるいヘルガーの「じごくのほのお」
ONE, TWO = (H.FIRE, DARK), (H.FIRE, DARK, DARK)


# ---------------------------------------------------------------- 盤面


def board(key, *, energy=ONE, opponent=H.CHANSEY, opponent_bench=(), bench=()):
    """プレイヤー 0 のわるいヘルガーが「じごくのほのお」を使う。悪エネルギーカードがついていれば、1 枚をトラッシュして 20 を追加する（目安 30）。"""
    state = build_test_state([{"active": {"card": HOUNDOOM, "evolved_from": HOUNDOUR, "energy": list(energy)}, "bench": list(bench), "deck": [H.FIRE] * 10},
                              {"active": dict(opponent) if isinstance(opponent, dict) else {"card": opponent}, "bench": list(opponent_bench), "deck": [H.FIRE] * 10}],
                             turn_number=TURN, current_player=0)
    return under(state, key)


def finish(state, stop_at=None):
    while state.decision is not None and state.decision.kind != stop_at:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, d.options[:1]))
    return state


def played(key=TR30, **kw):
    state = board(key, **kw)
    return state, finish(apply_kernel(state, USE))


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


def damages(state, done):
    return [e for e in done.log[len(state.log):] if e["kind"] == "damage"]


def stops(test, state, command, code, mode=None):
    before = snap(state)
    with test.assertRaises(UnsupportedError) as raised:
        apply_kernel(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
    test.assertEqual(raised.exception.code, code)
    test.assertEqual(snap(state), before)


class RegistrationTest(unittest.TestCase):
    def test_tr30_set_members_and_digests(self):
        spec = C.SETS[TR30]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr29 = C.SETS[TR29]
        self.assertEqual(len(tr29.members), 47)
        self.assertEqual(spec.members, tr29.members + ((CONV_ID, 1),))  # TR29@1 の 47 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR30])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (DK1,))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-19", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if DK1 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr30(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(board(key), DK1), key)
        found = C.continuation_for(board(TR30), DK1)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), DK1, DK1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_strict_sets_still_stop_in_every_mode(self):
        """厳密側: 決定（トラッシュするカード）を答えたところで止まる。宣言は受け付けるので、答えで比べる。"""
        for key in STRICT_SETS:
            for energy in (ONE, TWO):
                with self.subTest(key=key, energy=energy):
                    self.assertTrue(strict_stop(self, board(key, energy=energy)))


def strict_stop(test, state):
    """宣言か、トラッシュするカードの決定の答えのどちらかで、DK1 で止まる（状態は変わらない）。"""
    try:
        asked = apply_kernel(state, USE)
    except UnsupportedError as error:
        test.assertEqual(error.code, DK1)
        return True
    d = asked.decision
    stops(test, asked, ResolveDecision(d.player, d.id, d.options[:1]), DK1)
    return True


class AppliesTest(unittest.TestCase):
    def test_discarded_bonus_is_added_at_step_5(self):
        """悪エネルギー 1 枚: トラッシュして 30 + 20、トラッシュしたカードの「+10」で 60。2 枚: 残った 1 枚の「+10」も加わって 70。弱点（×2）のあとに加える（110・120）。"""
        for energy, opponent, amount, steps in ((ONE, H.CHANSEY, 60, 1), (TWO, H.CHANSEY, 70, 2), (ONE, H.BULBASAUR, 110, 1), (TWO, H.BULBASAUR, 120, 2)):
            with self.subTest(energy=energy, opponent=opponent):
                state, done = played(energy=energy, opponent=opponent)
                attacker, defender = state.players[0].active, state.players[1].active
                found = records(done)
                self.assertEqual(len(found), 1)
                record = found[0]
                card = record["card"]
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, DK1, DK1))
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["target"], record["amount"]),
                                 (0, ATTACK, attacker.pokemon_id, defender.pokemon_id, 10))
                self.assertIn(card, attacker.energy)
                self.assertEqual(state.cards[card].card_id, DARK)
                kinds = new_kinds(state, done)
                at = kinds.index("convention_applied")
                self.assertEqual(kinds[at:at + 3], ["convention_applied", "discard_energy", "damage"])
                hit = damages(state, done)
                self.assertEqual([e["amount"] for e in hit], [amount])
                self.assertEqual(sorted(m[2] for m in hit[0]["modifiers"]), [10] * steps)
                self.assertIn((5, card, 10), [tuple(m) for m in hit[0]["modifiers"]])
                self.assertEqual([name for name, _ in hit[0]["steps"] if name.startswith("5 ")], ["5 悪エネルギー"] * steps)
                self.assertEqual(hit[0]["steps"][-steps - 1][1], amount - 10 * steps)  # 5 段階の前（弱点の計算のあと）
                self.assertNotIn(card, done.players[0].active.energy)
                self.assertIn(card, done.players[0].discard)
                self.assertEqual(len(done.players[0].active.energy), len(energy) - 1)
                audited(self, done)

    def test_every_preflight_mode_gives_the_same_result(self):
        for energy in (ONE, TWO):
            with self.subTest(energy=energy):
                results = set()
                for mode in PREFLIGHT_MODES:
                    asked = apply_kernel(board(TR30, energy=energy), USE, preflight=mode)
                    d = asked.decision
                    results.add(snap(apply_kernel(asked, ResolveDecision(d.player, d.id, d.options[:1]), preflight=mode)))
                self.assertEqual(len(results), 1)

    def test_bonus_is_kept_across_a_later_decision(self):
        """トラッシュのあと、受けるポケモンの［シェルアーマー］を使うかの決定をまたいでも、当てはめる「+10」は同じ（使わない 60・使う 50）。保存と復元をはさんでも同じ。"""
        opponent = {"card": MISTYS_CLOYSTER, "evolved_from": MISTYS_SHELLDER}
        for use_armor, amount in ((False, 60), (True, 50)):
            for restore in (False, True):
                with self.subTest(use_armor=use_armor, restore=restore):
                    state = board(TR30, opponent=opponent)
                    asked = apply_kernel(state, USE)
                    asked = apply_kernel(asked, ResolveDecision(asked.decision.player, asked.decision.id, asked.decision.options[:1]))
                    d = asked.decision
                    self.assertEqual((d.player, d.min_choices, d.max_choices), (1, 0, 1))  # 受けるポケモンの持ち主の決定
                    self.assertEqual(len(records(asked)), 1)
                    if restore:
                        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
                        self.assertEqual(report.status, "restored")
                        asked = report.state
                        d = asked.decision
                    done = finish(apply_kernel(asked, ResolveDecision(d.player, d.id, d.options[:1] if use_armor else ())))
                    hit = damages(state, done)
                    self.assertEqual([e["amount"] for e in hit], [amount])
                    self.assertIn((5, records(done)[0]["card"], 10), [tuple(m) for m in hit[0]["modifiers"]])
                    self.assertEqual(len(records(done)), 1)
                    audited(self, done)


class BoundaryTest(unittest.TestCase):
    def test_without_dark_energy_the_log_is_the_same_as_the_previous_set(self):
        """境界: 悪エネルギーカードがついていない（止まらない場面）なら、1 つ前の集合（TR29）・既定の集合と同じログで、記録はない（目安の 30）。"""
        logs = [[dict(e) for e in played(key, energy=(H.FIRE, H.WATER))[1].log] for key in (TR30, TR29, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[0], logs[2])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
        self.assertEqual([e["amount"] for e in logs[0] if e["kind"] == "damage"], [30])

    def test_protected_defender_the_log_is_the_same_as_the_previous_set(self):
        """境界: 相手の対戦ポケモンがダメージを受けない（受けるダメージが変わらないので止まらない場面）なら、今までどおりトラッシュだけをして、記録はない。"""
        opponent = {"card": H.CHANSEY, "prevent_damage": TURN - 1}
        logs = [[dict(e) for e in played(key, opponent=opponent)[1].log] for key in (TR30, TR29, C.DEFAULT_SET)]
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[0], logs[2])
        self.assertFalse([e for e in logs[0] if e["kind"] == "convention_applied"])
        self.assertTrue([e for e in logs[0] if e["kind"] == "discard_energy"])
        self.assertFalse([e for e in logs[0] if e["kind"] == "damage"])


class OtherStopsTest(unittest.TestCase):
    def test_status_at_attack_power_in_play_still_stops(self):
        """ワザが使われた時の特殊状態で決める特殊能力（エリカのフシギソウの［くつろぐかおり］）が場にある場面は、この規約では続けない（TR30 でも DK1 で止める）。
        隣: その特殊能力がなければ続ける。"""
        opponent = {"card": H.ERIKAS_IVYSAUR, "evolved_from": H.ERIKAS_BULBASAUR}  # ［くつろぐかおり］はバトル場ではたらく
        for key in (TR30, C.DEFAULT_SET):
            with self.subTest(key=key):
                self.assertTrue(strict_stop(self, board(key, opponent=opponent)))
        self.assertEqual(len(records(played(opponent=H.ERIKAS_BULBASAUR)[1])), 1)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr30(self):
        game = A.HostedGame(board(TR30).clone())
        self.assertEqual(game.submit(USE, submitter=0).outcome, D.ACCEPTED)
        d = game.state.decision
        self.assertEqual(game.submit(ResolveDecision(d.player, d.id, d.options[:1]), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(records(game.state)[0]["source"], ATTACK)
        game = A.HostedGame(board(C.DEFAULT_SET).clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(USE, submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_record(self):
        done = played()[1]
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(done)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR30))
        self.assertEqual(snap(report.state), snap(done))
        self.assertEqual(len(records(report.state)), 1)


class AuditTest(unittest.TestCase):
    def done(self, energy=ONE):
        return played(energy=energy)[1]

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for energy in (ONE, TWO):
            done = self.done(energy)
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("extra_field", lambda log, i: log[i].update(target_owner=1)), ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                                  ("missing_target", lambda log, i: log[i].pop("target")), ("same_target", lambda log, i: log[i].update(target=log[i]["pokemon_id"])),
                                  ("missing_card", lambda log, i: log[i].pop("card")), ("other_card", lambda log, i: log[i].update(card=99)),
                                  ("missing_amount", lambda log, i: log[i].pop("amount")), ("other_amount", lambda log, i: log[i].update(amount=20)),
                                  ("zero_amount", lambda log, i: log[i].update(amount=0)),
                                  ("bad_player", lambda log, i: log[i].update(player=2)), ("other_player", lambda log, i: log[i].update(player=1)),
                                  ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)),
                                  ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                                  ("wrong_version", lambda log, i: log[i].update(version=2)),
                                  ("power_key", lambda log, i: log[i].update(source=f"{HOUNDOOM}@power0")),
                                  ("other_attack", lambda log, i: log[i].update(source=f"{HOUNDOOM}#0")),
                                  ("no_declaration", lambda log, i: [log.pop(j) for j in reversed(range(i)) if log[j]["kind"] == "attack"]),
                                  ("no_discard", lambda log, i: log.pop(i + 1)),
                                  ("damage_without_bonus", lambda log, i: log[i + 2].update(modifiers=tuple(m for m in log[i + 2]["modifiers"] if m[1] != log[i]["card"]))),
                                  ("twice", lambda log, i: log.insert(i, dict(log[i])))):
                with self.subTest(energy=energy, label=label):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR29)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        seen = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr30-v0.277.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr30-v0.277.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR30[0], 1, C.PINNED_SET_DIGESTS[TR30], len(C.SETS[TR30].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual({s["damage"] for s in data["scenes"]}, {60, 70, 110, 120})
        self.assertEqual({s["site"] for s in data["not_covered"]}, {"status_at_attack_power", "non_additive_modifier"})
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR30@1", DK1, data["convention"]["digest"], data["set"]["digest"], "2026-12-19", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.272.md"):
            self.assertIn("play-convention-tr30-v0.277.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
