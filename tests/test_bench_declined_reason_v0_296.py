"""v0.296（docs/bench-declined-reason-v0.296.md）: 山札からベンチに出さなかったログ ``bench_from_deck_declined`` の 2 か所（［マグネット］・山札から好きなだけベンチに出すワザ）に、
v0.150 の出さなかった理由 ``reason``（``declined``・``no_target``。山札の中身の情報なので本人だけ）を書く。

v0.295 のやり直しの局で、観測の監査が「ログの写しが、見てよい内部の記録と違う」を出した（理由のないログに、観測が相手の写しにだけ空の ``hidden`` をつけ、監査は記録と同じはずと
確かめる）。ほかの所と同じ形にそろえて直す。観測・監査の決まり・規約の集合は変えない。
"""

from __future__ import annotations

import pathlib
import unittest

from kyuura_engine import UsePokemonPower
from kyuura_engine import observation as O
from kyuura_engine.observation import visible_log
from tests import helpers as H
from tests import test_count_condition_switch_return_v0_40 as T40
from tests import test_movement_damage_reactions_v0_87 as T87
from tests.helpers import apply_kernel, with_coin_results
from tests.test_play_convention_tr11_v0_258 import audited

ROOT = pathlib.Path(__file__).resolve().parent.parent


def declined(state):
    return [e for e in state.log if e["kind"] == "bench_from_deck_declined"]


def magnet(deck):
    state = T87.board(T87.mon(H.MAGNEMITE_QSG), deck=deck)
    asked = apply_kernel(with_coin_results(state, T87.HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return asked, T87.answer(asked, ())


class MagnetTest(unittest.TestCase):
    def test_declined_with_candidates(self):
        asked, done = magnet([H.MAGNEMITE_QSG, T87.W, T87.W])
        self.assertEqual(len(asked.decision.options), 1)
        [event] = declined(done)
        self.assertEqual((event["reason"], event["power"]), ("declined", f"{H.MAGNEMITE_QSG}@power0"))
        audited(self, done)

    def test_no_target(self):
        asked, done = magnet([T87.W, T87.W])
        self.assertEqual(asked.decision.options, ())
        [event] = declined(done)
        self.assertEqual(event["reason"], "no_target")
        audited(self, done)

    def test_reason_is_seen_only_by_the_player(self):
        for deck in ([H.MAGNEMITE_QSG, T87.W], [T87.W]):
            done = magnet(deck)[1]
            i = next(i for i, e in enumerate(done.log) if e["kind"] == "bench_from_deck_declined")
            own, other, watcher = (visible_log(done, viewer)[i] for viewer in (0, 1, None))
            self.assertEqual(own, dict(done.log[i]))
            for shown in (other, watcher):
                self.assertNotIn("reason", shown)
                self.assertEqual(shown["hidden"], {"reason": None})
                self.assertEqual({k: v for k, v in shown.items() if k != "hidden"}, {k: v for k, v in done.log[i].items() if k != "reason"})


class GroupAttackTest(unittest.TestCase):
    def test_choose_none_writes_declined(self):
        state = T40.board(T40.mon(T40.KOGAS_ZUBAT), deck=(T40.KOGAS_ZUBAT, T40.FIRE, T40.KOGAS_ZUBAT))
        done = T40.play(state, T40.UseAttack(0, 0), [()])
        [event] = declined(done)
        self.assertEqual(event["reason"], "declined")
        self.assertEqual(event["names"], ("キョウのズバット",))
        self.assertEqual(visible_log(done, 1)[done.log.index(event)]["hidden"], {"reason": None})
        audited(self, done)


class SourceTest(unittest.TestCase):
    def test_every_emission_writes_a_reason(self):
        """エンジンの中の ``bench_from_deck_declined`` を出す所は、どれも ``reason`` を書く（観測の ``PRIVATE_FIELDS`` の項目）。"""
        self.assertEqual(O.PRIVATE_FIELDS["bench_from_deck_declined"][0], ("reason",))
        sites = 0
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            start = 0
            while (i := text.find('add_event("bench_from_deck_declined"', start)) >= 0:
                call = text[i:text.index(")\n", i)]
                self.assertIn("reason=", call, f"{path.name}: {call[:80]}")
                sites += 1
                start = i + 1
        self.assertEqual(sites, 3)

    def test_document(self):
        doc = (ROOT / "docs" / "bench-declined-reason-v0.296.md").read_text(encoding="utf-8")
        for word in ("bench_from_deck_declined", "reason", "no_target", "v0.150", "v0.295"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("bench-declined-reason-v0.296.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
