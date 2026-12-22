"""v0.327（docs/log-list-snapshot-v0.327.md）: ログの項目の並びが list だと、そのあとの対戦の状態を保存できない（``SnapshotSaveError``）誤りの直し。

list を書いていたのは 3 か所: 続行規約 v0.267（控えへのダメージの弱点・抵抗力）・v0.269（ダメージを受けないポケモンへのコイン）の記録と、［アレルギーほうし］（v0.119）のログ。
"""

from __future__ import annotations

import ast
import pathlib
import unittest

from kyuura_engine import ResolveDecision, apply_command
from kyuura_engine import snapshot as S
from tests import test_damage_reactions_poison_sleep_v0_119 as T119
from tests import test_play_convention_tr20_v0_267 as T20
from tests import test_play_convention_tr22_v0_269 as T22

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45 = ("CS-KYUURA-PLAY-TR45", 1)


def round_trip(state):
    report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
    return report.status, [dict(e) for e in report.state.log]


class LogListSnapshotTest(unittest.TestCase):
    def saved(self, state, kind, field):
        event = [e for e in state.log if e["kind"] == kind and field in e][-1]
        self.assertIsInstance(event[field], tuple)
        self.assertEqual(round_trip(state), ("restored", [dict(e) for e in state.log]))

    def test_prevented_coin_damage_record(self):
        for scene in T22.SCENES:
            with self.subTest(scene=scene):
                self.saved(T22.use(scene, T22.board(scene, TR45)), "convention_applied", "pokemon_ids")

    def test_bench_damage_record(self):
        for label, state in (("earthquake", T20.use(T20.earthquake(TR45))), ("selfdestruct", T20.use(T20.selfdestruct(TR45)))):
            with self.subTest(label=label):
                self.saved(state, "convention_applied", "pokemon_ids")
        waiting = T20.spark(TR45)
        self.saved(apply_command(waiting, ResolveDecision(0, waiting.decision.id, waiting.decision.options[-1:])), "convention_applied", "pokemon_ids")

    def test_allergy_spores_in_the_default_set(self):
        state = T119.board(T119.mon(T119.H.GASTLY, (T119.PS, T119.PS)), discard=(T119.PS, T119.PS), opponent=T119.mon(T119.H.HITMONCHAN), opponent_bench=(T119.mon(T119.PARASECT),))
        self.saved(T119.attack(state, 1), "discard_protected", "protected_by")

    def test_no_event_field_is_written_as_a_list(self):
        """ログを書く呼び出し（``add_event``・``record_application``）の項目に、list の式を直接渡さない。"""
        found = []
        for path in sorted((ROOT / "kyuura_engine").rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) in ("add_event", "record_application"):
                    for keyword in node.keywords:
                        value = keyword.value
                        if isinstance(value, (ast.List, ast.ListComp)) or isinstance(value, ast.Call) and getattr(value.func, "id", None) in ("list", "sorted"):
                            found.append(f"{path.name}:{value.lineno} {keyword.arg}")
        self.assertEqual(found, [])

    def test_document(self):
        doc = (ROOT / "docs" / "log-list-snapshot-v0.327.md").read_text(encoding="utf-8")
        for word in ("SnapshotSaveError", "PC-PREVENTED-COIN-DAMAGE-FLIPPED", "PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED", "アレルギーほうし"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("log-list-snapshot-v0.327.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
