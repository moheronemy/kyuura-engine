"""v0.262（docs/play-convention-tr15-v0.262.md）: 必要なエネルギーに無色がまざるワザの「多い「水」エネルギー」の数え方（HC4）のプレイ用の続行規約
PC-EXTRA-ENERGY-COLORLESS@1（開発用の集合 CS-KYUURA-PLAY-TR15@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D4 の案 A: 無色のぶんを「水」以外のエネルギーから先に払ったものとして、残った「水」エネルギーを
数える）。明示的に選んだ TR15 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（HC4 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR14）は今のまま、宣言の前に止まる（状態・ログ・乱数は変わらない）
- TR15: 数えた数とダメージ。読み方で数が変わらない盤面は、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr14_v0_261 as T14
from tests.helpers import build_test_state
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR15, TR14 = ("CS-KYUURA-PLAY-TR15", 1), ("CS-KYUURA-PLAY-TR14", 1)
CONV_ID = "PC-EXTRA-ENERGY-COLORLESS"
HC4 = "UNRESOLVED_EXTRA_ENERGY_COLORLESS"
STRICT_SETS = (C.DEFAULT_SET, TR14)
EXISTING_SET_DIGESTS = {**T14.EXISTING_SET_DIGESTS, TR14: "sha256:401ae6ac980f0e4b4c12b8ce133ebbda2b6ff9f31518263f275e4c208657a333"}
under, snap, audited, new_kinds, apply_kernel = T11.under, T11.snap, T11.audited, T11.new_kinds, T11.apply_kernel
W, F, G = H.WATER, H.FIGHTING, H.GRASS
PSYDUCK = "PMCG4-019"  # 第4弾のコダック。みずでっぽう（水・無色）20+。多い「水」エネルギー 1 つにつき +10（2 つぶんまで）
# 型 ExtraEnergyDamageMixed で登録したワザ（版, 位置）
ATTACKS = (("ES2-008", 0), ("PMCG1-033", 0), ("PMCG2-023", 1), ("PMCG3-020", 0), ("PMCG3-021", 0), ("PMCG4-019", 1), ("neo2-016", 1))
# コダックについているエネルギー → (数える多い「水」エネルギーの数, ダメージ)。読み方で数が変わる盤面
COUNTED = {
    (W, W, F): (1, 30),     # 無色を闘で払う。「水」2 − 記号 1
    (W, W, W): (1, 30),     # ほかのエネルギーがないので、無色も「水」で払う。「水」3 − 記号 1 − 1
    (W, W, F, F): (1, 30),
    (W, W, W, F): (2, 40),  # 無色を闘で払う。「水」3 − 記号 1
}
# 読み方で数が変わらない盤面（規約を当てない）
SAME = {(W, F): 20, (W, F, F): 20, (W, W, W, W): 40, (W, W, W, W, F, F): 40, (W, W, W, W, W): 40}


def board(energy, card=PSYDUCK):
    me = {"active": {"card": card, "energy": list(energy)}, "bench": [H.RATTATA], "deck": [G] * 10, "prizes": 3}
    them = {"active": {"card": H.HITMONCHAN, "energy": []}, "bench": [H.RATTATA], "deck": [F] * 10, "prizes": 3}
    return build_test_state([me, them], turn_number=7)


def attack(state, index=1):
    return apply_kernel(state, UseAttack(0, index))


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


class RegistrationTest(unittest.TestCase):
    def test_tr15_set_members_and_digests(self):
        spec = C.SETS[TR15]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr14 = C.SETS[TR14]
        self.assertEqual(len(tr14.members), 33)
        self.assertEqual(spec.members, tr14.members + ((CONV_ID, 1),))  # TR14@1 の 33 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR15])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (HC4,))
        self.assertEqual(convention.content["record"], ["player", "source", "pokemon_id", "amount"])
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if HC4 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr15(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(under(board((W, W, F)), key), HC4), key)
        found = C.continuation_for(under(board((W, W, F)), TR15), HC4)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), HC4, HC4))

    def test_registered_attacks(self):
        """型 ExtraEnergyDamageMixed で登録したワザの一覧（どれも「水」・+10・2 つぶんまで）。"""
        cards = json.loads((ROOT / "kyuura_engine" / "data" / "kyuura_cards.json").read_text(encoding="utf-8"))
        cards = cards["cards"] if isinstance(cards, dict) else cards
        found = []
        for card in cards:
            for index in range(len(card.get("attacks") or ()) or 3):
                try:
                    entry = E.DEFAULT_EFFECTS.attack_entry(card["id"], index)
                except Exception:  # noqa: BLE001（登録のない位置）
                    entry = None
                if entry is not None and isinstance(entry.effect, E.ExtraEnergyDamageMixed):
                    found.append((card["id"], index))
                    self.assertEqual((entry.effect.energy_type, entry.effect.per_energy, entry.effect.max_extra), (W_TYPE, 10, 2), card["id"])
        self.assertEqual(sorted(found), sorted(ATTACKS))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


W_TYPE = E.DEFAULT_EFFECTS.attack_entry(PSYDUCK, 1).effect.energy_type


class StrictTest(unittest.TestCase):
    def test_declaration_still_stops(self):
        for key in STRICT_SETS:
            for energy in COUNTED:
                with self.subTest(key=key, energy=len(energy)):
                    state = under(board(energy), key)
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            apply_kernel(state, UseAttack(0, 1), preflight=mode)
                        self.assertEqual(raised.exception.code, HC4)
                    self.assertEqual(snap(state), before)


class CountTest(unittest.TestCase):
    def test_colorless_is_paid_from_other_energy_first(self):
        for energy, (extra, damage) in COUNTED.items():
            with self.subTest(energy=energy):
                state = under(board(energy), TR15)
                done = attack(state)
                self.assertEqual(new_kinds(state, done)[:3], ["attack", "convention_applied", "damage"])
                record = record_of(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, HC4, HC4))
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["amount"]),
                                 (0, f"{PSYDUCK}#1", state.players[0].active.pokemon_id, extra))
                self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [damage])
                self.assertEqual(repr(done.rng.getstate()), repr(state.rng.getstate()))
                audited(self, done)

    def test_boards_where_the_readings_agree_are_the_same_as_the_default_set(self):
        for energy, damage in SAME.items():
            with self.subTest(energy=energy):
                logs = []
                for key in (TR15, C.DEFAULT_SET):
                    done = attack(under(board(energy), key))
                    self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])
                    self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [damage])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])

    def test_every_registered_attack_continues(self):
        """登録したワザのうち 5 つ（進化の重なりを短く組めるもの）は、「水」エネルギーだけを必要な数より 1 つ多くつけた盤面（既定の集合では止まる）で、TR15 なら使える。
        オムスター・neo のニョロゾは同じ型の登録（``test_registered_attacks``）で確かめる。"""
        below = {"PMCG1-033": [H.POLIWAG, H.POLIWHIRL], "PMCG2-023": H.EEVEE, "PMCG3-020": H.HORSEA}
        for card, index in ATTACKS:
            if card in ("PMCG3-021", "neo2-016"):
                continue
            with self.subTest(card=card):
                cost = E.DEFAULT_EFFECTS.attack_entry(card, index)
                definition = build_test_state([{"active": {"card": card, "energy": [], **({"evolved_from": below[card]} if card in below else {})}, "bench": []},
                                               {"active": {"card": H.HITMONCHAN, "energy": []}, "bench": []}], turn_number=7)
                need = len(definition.card_def(definition.players[0].active.card).attacks[index].cost)
                self.assertIsNotNone(cost)

                def make(key):
                    me = {"active": {"card": card, "energy": [W] * (need + 1), **({"evolved_from": below[card]} if card in below else {})}, "bench": [H.RATTATA],
                          "deck": [G] * 10, "prizes": 3}
                    them = {"active": {"card": H.HITMONCHAN, "energy": []}, "bench": [H.RATTATA], "deck": [F] * 10, "prizes": 3}
                    return under(build_test_state([me, them], turn_number=7), key)

                with self.assertRaises(UnsupportedError) as raised:
                    apply_kernel(make(C.DEFAULT_SET), UseAttack(0, index))
                self.assertEqual(raised.exception.code, HC4)
                done = apply_kernel(make(TR15), UseAttack(0, index))
                self.assertEqual(record_of(done)["source"], f"{card}#{index}")
                audited(self, done)


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr15(self):
        state = under(board((W, W, F)), TR15)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(attack(state)))
        strict = under(board((W, W, F)), C.DEFAULT_SET)
        game = A.HostedGame(strict.clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        state = under(board((W, W, W, F)), TR15)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR15))
        self.assertEqual(snap(attack(report.state)), snap(attack(state)))


class AuditTest(unittest.TestCase):
    def done(self):
        return attack(under(board((W, W, F)), TR15))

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
        for label, change in (("extra_field", lambda log, i: log[i].update(available=1)), ("missing_amount", lambda log, i: log[i].pop("amount")),
                              ("negative_amount", lambda log, i: log[i].update(amount=-1)), ("bad_player", lambda log, i: log[i].update(player=2)),
                              ("other_user", lambda log, i: log[i].update(player=1)), ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")),
                              ("wrong_version", lambda log, i: log[i].update(version=2)), ("no_attack_key", lambda log, i: log[i].update(source="PMCG4-019")),
                              ("missing_pokemon", lambda log, i: log[i].pop("pokemon_id")),
                              ("after_damage", lambda log, i: log.insert(i + 1, log.pop(i))),
                              ("twice", lambda log, i: log.insert(i, dict(log[i])))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR14)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "pokemon_id", "amount"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr15-v0.262.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr15-v0.262.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR15[0], 1, C.PINNED_SET_DIGESTS[TR15], len(C.SETS[TR15].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual(sorted((a["card"], a["index"]) for a in data["attacks"]), sorted(ATTACKS))
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR15@1", HC4, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも", "実装の読み方"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr15-v0.262.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
