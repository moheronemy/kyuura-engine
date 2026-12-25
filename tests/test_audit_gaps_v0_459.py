"""v0.459（docs/audit-gaps-v0.459.md）: 0.458.0 の全デッキの対戦で、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。ダメージを受けなかった相手への「ダークフレイム」「いしなだれ」と、
ネオより前の説明の「たねポケモン」として、トラッシュからベンチに出したベイビィポケモン。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, HD, TL, TR = H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS, "CS-KYUURA-PLAY-TR137@1"
FIRE, FIGHTING, PSYCHIC, DARKNESS = "PMCG1-098", "PMCG1-102", "PMCG1-101", "neo1-095"
HOUNDOOM, GEODUDE, ODDISH, MARILL, WOOPER = "neo3-044", "NIP1X-004", "neo1-001", "neo1-025", "neo2-015"  # かくれる・まるくなる・ぬるぬる
HYPNO, MAGBY, REVIVE, SEARCH = "PMCG6-051", "NIP1X-002", "PMCG1-078", "PMCG1-090"
POOL = H.load_card_pool()


def named(name):
    return next(i for i, d in sorted(POOL.definitions.items()) if d.name_ja == name and d.supported and d.stage == "basic")


class DamageNotReceivedTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def play(self, cards, hand, guard, energy, count, evolve=None, side=HD):
        """プレイヤー 1 が ``guard`` のワザ（かくれるなど）を使ったすぐあとの、プレイヤー 0 のワザ。"""
        g = Game((deck(cards), deck({guard: 4})), (hand, (guard,)), conventions=TR)
        g.place(0, hand[0]).place(1, guard).start()
        for n in range(max(count, 2)):
            if n == 1 and evolve:
                g.evolve(0, evolve)
            if n < count:
                g.attach(0, energy)
            if n < max(count, 2) - 1:
                g.end()
                if n == max(count, 2) - 2:
                    g.attach(1)
                    g.state = H.with_coin_results(g.state, HD)
                    g.do(UseAttack(1, 0))
                else:
                    g.end()
        g.state = H.with_coin_results(g.state, side, side)
        return g.do(UseAttack(0, 0)).answer_all().state

    def test_dark_flame(self):
        """対戦で出た場面: ダメージを受けない相手への「ダークフレイム」。トラッシュは、受けなかったダメージの処理より前。"""
        base = named(POOL.get(HOUNDOOM).evolves_from)
        for guard, side in ((ODDISH, HD), (MARILL, HD), (WOOPER, TL)):
            with self.subTest(guard=guard):
                done = self.play({base: 4, HOUNDOOM: 4, FIRE: 30}, (base, HOUNDOOM, FIRE), guard, FIRE, 1, evolve=HOUNDOOM, side=side)
                at = position(done.log, kind="attack")
                kinds = [e["kind"] for e in done.log[at:]]
                self.assertEqual((kinds.count("damage"), kinds.count("discard_energy")), (0, 1))
                self.clean(done)
                bad = rewritten(done, lambda log: log.append(log.pop(at + kinds.index("discard_energy"))))  # あとでトラッシュした記録なら見つける
                self.assertNotEqual(log_problems(bad), [])

    def test_rock_slide_on_the_active_pokemon(self):
        """「いしなだれ」で、ダメージを受けない相手の対戦ポケモンを選んだ規約の記録（総当たりで見つけた）。"""
        for guard, side in ((ODDISH, HD), (MARILL, HD), (WOOPER, TL)):
            with self.subTest(guard=guard):
                done = self.play({GEODUDE: 4, FIGHTING: 30}, (GEODUDE,) + (FIGHTING,) * len(POOL.get(GEODUDE).attacks[0].cost), guard, FIGHTING, len(POOL.get(GEODUDE).attacks[0].cost), side=side)
                at = position(done.log, convention="PC-CHOSEN-ACTIVE-EXTRA-DAMAGE")
                self.clean(done)
                self.assertNotEqual(s2a_problems(rewritten(done, lambda log: log[at].update(pokemon_id=99))), [])


class BabyFromDiscardTest(unittest.TestCase):
    def test_baby_pokemon_is_basic_in_text_before_neo(self):
        """対戦で出た場面: ネオより前の「よみがえらせる」・「元気のかけら」で、トラッシュのベイビィポケモンをベンチに出す（公式ルール p.325）。"""
        drowzee = named(POOL.get(HYPNO).evolves_from)
        for revive in (False, True):
            with self.subTest(revive=revive):
                g = Game((deck({drowzee: 4, HYPNO: 4, PSYCHIC: 30}), deck({MAGBY: 4, H.CHANSEY: 4, REVIVE: 4, SEARCH: 4})), ((drowzee, HYPNO, PSYCHIC), (H.CHANSEY, MAGBY, REVIVE, SEARCH)), conventions=TR)
                g.place(0, drowzee).place(1, H.CHANSEY).start().attach(0, PSYCHIC).end()
                magby, other = g.uid(1, MAGBY), next(u for u in g.state.players[1].hand if g.state.cards[u].card_id == W)
                g.trainer(1, SEARCH)
                d = g.state.decision
                g.do(ResolveDecision(1, d.id, (magby, other))).answer_all()
                self.assertIn(magby, g.state.players[1].discard)
                if revive:
                    g.trainer(1, REVIVE)
                else:
                    g.end().evolve(0, HYPNO).do(UseAttack(0, 0))
                g.do(ResolveDecision(g.state.decision.player, g.state.decision.id, (magby,))).answer_all()
                self.assertEqual([p.card for p in g.state.players[1].bench], [magby])
                self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
                at = position(g.state.log, kind="bench_from_discard")
                twin = next(u for u, c in g.state.cards.items() if c.owner == 1 and c.card_id == MAGBY and u != magby and u not in g.state.players[1].discard)
                bad = rewritten(g.state, lambda log: log[at].update(card=twin))  # トラッシュにないブビィを出した記録なら見つける
                self.assertNotEqual(log_problems(bad), [])


if __name__ == "__main__":
    unittest.main()
