"""v0.449（docs/audit-ninja-trick-v0.449.md）: 0.446.0 の全デッキの対戦で、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。
「変わり身の術」で入れかわった相手へのワザと、受けるときのコインでダメージを受けなかった相手への「メラメラ」。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack
from kyuura_engine.decisions import NINJA_TRICK
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, HD, TL, TR = H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS, "CS-KYUURA-PLAY-TR133@1"
FIRE, FIGHTING, GRASS, LIGHTNING = "PMCG1-098", "PMCG1-102", "PMCG1-097", "PMCG1-100"
EKANS, KOFFING, TRICK = H.KOGAS_EKANS, H.KOGAS_KOFFING, H.KOGAS_NINJA_TRICK
SHELLDER, LAPRAS, HORSEA, SEADRA, SCYTHER = "GD2-006", "SI-018", "ES3-015", "ES3-016", "neo2-008"
TOGEPI, MAGNEMITE = "neo4-088", "neo2-043"
CHARMANDER, HITMONCHAN = "PMCG6-025", "neo4-070"


class NinjaTrickAuditTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def trick(self, cards, want, moves, attack, *sides, switch=True):
        """プレイヤー 0 が ``moves`` のように準備し、「変わり身の術」のついたキョウのアーボに ``attack``。``switch`` なら控えのキョウのドガースと入れ替える。"""
        g = Game((deck(cards), deck({EKANS: 4, KOFFING: 4, TRICK: 4})), (want, (EKANS, KOFFING, TRICK)), conventions=TR)
        g.place(0, want[0]).place(1, EKANS, (KOFFING,)).start()
        moves(g)
        if sides:
            g.state = H.with_coin_results(g.state, *sides)
        g.do(attack)
        while g.state.decision is not None:
            d = g.state.decision
            if d.kind == NINJA_TRICK:
                g.do(ResolveDecision(d.player, d.id, tuple(d.options[:1]) if switch else ()))
            else:
                g.answer()
        self.assertEqual(sum(e["kind"] == "ninja_trick" for e in g.state.log), int(switch))
        self.clean(g.state)
        return g.state

    @staticmethod
    def ready(count, card=W):
        """``count`` 回エネルギーをつける。最初の相手の番に「変わり身の術」をつける。"""
        def moves(g):
            for n in range(count):
                g.attach(0, card)
                if n == 0:
                    g.end().do(PlayTrainer(1, g.uid(1, TRICK))).answer_all().end()
                elif n < count - 1:
                    g.end(2)
        return moves

    def test_clamp_after_the_switch(self):
        """対戦で出た場面: 「からではさむ」。ダメージとマヒは、入れ替えて出たポケモンが受ける。"""
        for switch in (True, False):
            with self.subTest(switch=switch):
                done = self.trick({SHELLDER: 4}, (SHELLDER, W, W), self.ready(2), UseAttack(0, 1), HD, switch=switch)
                at = position(done.log, kind="special_condition")
                old = next(p for p in done.players[1].bench) if switch else None
                self.assertEqual(done.log[at]["pokemon_id"], done.players[1].active.pokemon_id)
                if switch:  # 入れ替える前のポケモンがマヒになった記録なら見つける
                    bad = rewritten(done, lambda log: log[at].update(pokemon_id=old.pokemon_id, pokemon=old.card))
                    self.assertNotEqual(log_problems(bad), [])

    def test_water_bomb_after_the_switch(self):
        """対戦で出た場面: 「ウォーターボム」の配る先は、入れ替えたあとの控え（入れ替えでベンチにもどったポケモン）。"""
        def moves(g):
            g.attach(0).end().do(PlayTrainer(1, g.uid(1, TRICK))).answer_all().end().evolve(0, SEADRA).attach(0).end(2).attach(0)

        done = self.trick({HORSEA: 4, SEADRA: 4}, (HORSEA, SEADRA, W, W, W), moves, UseAttack(0, 0))
        at = position(done.log, kind="damage_allocated")
        self.assertEqual(done.log[at]["targets"], tuple(p.pokemon_id for p in done.players[1].bench))
        bad = rewritten(done, lambda log: log[at].update(targets=(done.players[1].active.pokemon_id,)))
        self.assertTrue([p for p in log_problems(bad) if "の配分" in p])

    def test_other_attacks_after_the_switch(self):
        """同じ数えもれのあった、ほかの確かめのワザ（回復・コインの数・持続する効果・ロックオン）。"""
        for card, attack, energy, count in ((LAPRAS, 0, W, 1), (SCYTHER, 0, GRASS, 2), (TOGEPI, 0, W, 1), (MAGNEMITE, 0, LIGHTNING, 1)):
            with self.subTest(card=card):
                self.trick({card: 4, energy: 30}, (card,) + (energy,) * count, self.ready(count, energy), UseAttack(0, attack))

    def test_kindle_after_dodge(self):
        """対戦で出た場面: 「かわす」の「おもて」でダメージを受けなくても、「メラメラ」のトラッシュはダメージの処理のあと。"""
        for side, damaged in ((HD, 0), (TL, 1)):
            with self.subTest(side=side):
                g = Game((deck({CHARMANDER: 4, FIRE: 30}), deck({HITMONCHAN: 4, FIGHTING: 30})), ((CHARMANDER, FIRE), (HITMONCHAN, FIGHTING)), conventions=TR)
                g.place(0, CHARMANDER).place(1, HITMONCHAN).start().end().attach(1, FIGHTING)
                index = next(i for i, a in enumerate(g.state.definitions[HITMONCHAN].attacks) if a.name_ja == "かわす")
                g.do(UseAttack(1, index)).answer_all().attach(0, FIRE)
                g.state = H.with_coin_results(g.state, side)
                done = g.do(UseAttack(0, 0)).answer_all().state
                at = position(done.log, kind="attack")
                self.assertEqual([sum(e["kind"] == k for e in done.log[at:]) for k in ("damage", "discard_energy", "discard_attached_energy")], [damaged, 1, 1])
                self.clean(done)
                if side is HD:  # コインの記録がなければ、今までどおり見つける
                    guard = next(i for i in range(at, len(done.log)) if done.log[i]["kind"] == "timed_damage_guard_check")
                    self.assertTrue([p for p in log_problems(rewritten(done, lambda log: log.pop(guard))) if "ダメージの要素より前" in p])


if __name__ == "__main__":
    unittest.main()
