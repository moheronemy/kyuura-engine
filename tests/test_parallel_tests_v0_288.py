"""v0.288: 並べて実行する道具と、カードデータの採用の記録の検査の索引。"""

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import check_card_sources as cs  # noqa: E402
from kyuura_engine.cards import read_extract  # noqa: E402
from kyuura_engine.effects import DEFAULT_EFFECTS  # noqa: E402

DOC = ROOT / "docs" / "parallel-tests-v0.288.md"
DATA = ROOT / "docs" / "parallel-tests-v0.288.json"


def scanned_targets(registry, card_id):
    """v0.287 までの探し方（全部の登録を並べ直して、そのカードのものを拾う）。"""
    found = {}
    for key in registry.attack_keys():
        entry = registry.attack_entry(key.card_id, key.attack_index)
        if key.card_id == card_id and entry.play_text_ja is not None:
            found[f"attack/{key.attack_index}"] = entry
    for key in registry.power_keys():
        if key.card_id == card_id:
            found[f"power/{key.power_index}"] = registry.power_entry(key.card_id, key.power_index)
    if card_id in registry.trainer_ids():
        found["trainer"] = registry.trainer_entry(card_id)
    if card_id in registry.energy_ids():
        found["energy"] = registry.energy_entry(card_id)
    return found


def scanned_registered(registry):
    return ({k.card_id for k in registry.attack_keys()} | {k.card_id for k in registry.power_keys()}
            | set(registry.trainer_ids()) | set(registry.energy_ids()))


class IndexTest(unittest.TestCase):
    def test_index_gives_the_same_targets_in_the_same_order(self):
        ids = [card["id"] for card in read_extract()["cards"]]
        self.assertGreater(len(ids), 1000)
        for card_id in ids:
            self.assertEqual(list(cs.play_text_targets(DEFAULT_EFFECTS, card_id).items()),
                             list(scanned_targets(DEFAULT_EFFECTS, card_id).items()), card_id)
        self.assertEqual(cs.registered_cards(DEFAULT_EFFECTS), scanned_registered(DEFAULT_EFFECTS))

    def test_each_registry_has_its_own_index(self):
        key = next(k for k in DEFAULT_EFFECTS.attack_keys()
                   if DEFAULT_EFFECTS.attack_entry(k.card_id, k.attack_index).play_text_ja is not None)
        target = f"attack/{key.attack_index}"
        self.assertIn(target, cs.play_text_targets(DEFAULT_EFFECTS, key.card_id))
        smaller = DEFAULT_EFFECTS.without_attacks("test-v0-288", [key])
        self.assertNotIn(target, cs.play_text_targets(smaller, key.card_id))
        self.assertIn(target, cs.play_text_targets(DEFAULT_EFFECTS, key.card_id))  # 元の登録表の索引は変わらない
        self.assertEqual(cs.play_text_targets(smaller, key.card_id), scanned_targets(smaller, key.card_id))
        self.assertEqual(cs.registered_cards(smaller), scanned_registered(smaller))

    def test_returned_values_are_fresh(self):
        card_id = DEFAULT_EFFECTS.attack_keys()[0].card_id
        cs.play_text_targets(DEFAULT_EFFECTS, card_id)["x"] = None
        cs.registered_cards(DEFAULT_EFFECTS).add("x")
        self.assertNotIn("x", cs.play_text_targets(DEFAULT_EFFECTS, card_id))
        self.assertNotIn("x", cs.registered_cards(DEFAULT_EFFECTS))


class DocumentTest(unittest.TestCase):
    def test_document_and_data(self):
        data = json.loads(DATA.read_text(encoding="utf-8"))
        text = DOC.read_text(encoding="utf-8")
        self.assertEqual(data["version"], "0.288.0")
        self.assertFalse(data["engine_behavior_changed"] or data["conventions_changed"] or data["export_format_changed"])
        self.assertEqual(data["tests_removed"], 0)
        self.assertEqual(data["runner"]["default_jobs"], 1)
        self.assertIn("--jobs", text)
        self.assertIn("_registry_index", text)
        self.assertIn("[同名の JSON](parallel-tests-v0.288.json)", text)
        for run in data["measurements"]["runs"]:
            self.assertEqual((run["failures"], run["errors"], run["skipped"]), (0, 0, 1))


if __name__ == "__main__":
    unittest.main()
