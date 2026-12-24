"""v0.436（docs/audit-gaps-v0.436.md）: 0.435.0 の全デッキの対戦で、監査が誤って指摘した 4 つの場面を直す（エンジンの処理は正しい）。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, HD, TL, TR = H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS, "CS-KYUURA-PLAY-TR125@1"
FIRE, PSYCHIC, FIGHTING = "PMCG1-098", "PMCG1-101", "PMCG1-102"
TENTACOOL, TENTACRUEL, ELEKID, SHELLDER = "PMCG3-011", "SI-016", "neo1-044", "PMCG3-012"
PIDGEY, PIDGEOTTO, PIDGEOT, HITMONCHAN = "PMCG1-059", "PMCG1-066", "PMCG2-043", "neo4-070"
MEW, SNORLAX, ABRA, KADABRA, HO_OH = "PR1-021", "PMCG6-073", "PMCG1-043", "ES3-020", "neo3-011"


class AuditGapsTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g

    def test_draw_attack_failed_by_the_baby_rule(self):
        """「しょくしゅをつかう」が、ベイビィポケモンのルールのコインの「うら」で失敗すると、説明のコインも引くこともない。「おもて」なら、今までどおり数える。"""
        for side, draws in ((TL, 0), (HD, 1)):
            with self.subTest(side=side):
                g = Game((deck({TENTACOOL: 4, TENTACRUEL: 4}), deck({ELEKID: 4})), ((TENTACOOL, TENTACRUEL, W, W), (ELEKID,)), conventions=TR)
                g.place(0, TENTACOOL).place(1, ELEKID).start().attach(0).end(2).evolve(0, TENTACRUEL).attach(0)
                done = self.coins(g, side, HD, HD).do(UseAttack(0, 0)).answer_all().state
                at = position(done.log, kind="attack")
                self.assertEqual(sum(e["kind"] == "draw" and e["player"] == 0 for e in done.log[at:]), draws)
                self.clean(done)
                if side is TL:  # 失敗したのに引いた記録があれば見つける
                    bad = rewritten(done, lambda log: log.insert(position(log, kind="attack_failed") + 1, {"kind": "draw", "turn": log[at]["turn"], "player": 0, "cards": (done.players[0].deck[0],)}))
                    self.assertTrue([p for p in log_problems(bad) if "説明の処理の前に失敗したのに" in p])
                else:  # 引いた記録がなければ、今までどおり見つける
                    first = next(i for i in range(at, len(done.log)) if done.log[i]["kind"] == "draw" and done.log[i]["player"] == 0)
                    self.assertTrue([p for p in log_problems(rewritten(done, lambda log: log.pop(first))) if "引いた回数 0" in p])

    def test_draw_attack_failed_by_confusion(self):
        """「しょくしゅをつかう」が、こんらんのコインの「うら」で失敗すると、説明のコインも引くこともない。"""
        g = Game((deck({TENTACOOL: 4, TENTACRUEL: 4}), deck({SHELLDER: 4})), ((TENTACOOL, TENTACRUEL, W, W), (SHELLDER, W, W)), conventions=TR)
        g.place(0, TENTACOOL).place(1, SHELLDER).start().attach(0).end().attach(1).end().evolve(0, TENTACRUEL).end()
        self.coins(g, HD).do(UseAttack(1, 0)).answer_all()
        done = self.coins(g, TL).do(UseAttack(0, 0)).answer_all().state
        at = position(done.log, kind="attack")
        self.assertEqual([sum(e["kind"] == k and e["player"] == 0 for e in done.log[at:]) for k in ("confusion_damage", "draw")], [1, 0])
        self.clean(done)

    def test_hurricane_after_dodge(self):
        """「かわす」の「おもて」でダメージを受けなかったエビワラーも、「ハリケーン」で手札にもどる（「ダメージ以外の効果は受ける」）。"""
        for side, damage in ((HD, 0), (TL, 1)):
            with self.subTest(side=side):
                g = Game((deck({PIDGEY: 4, PIDGEOTTO: 4, PIDGEOT: 4}), deck({HITMONCHAN: 4, FIGHTING: 30})),
                         ((PIDGEY, PIDGEOTTO, PIDGEOT, W, W, W), (HITMONCHAN, HITMONCHAN, FIGHTING)), conventions=TR)
                g.place(0, PIDGEY).place(1, HITMONCHAN, (HITMONCHAN,)).start().attach(0).end(2).evolve(0, PIDGEOTTO).attach(0).end(2).evolve(0, PIDGEOT).attach(0).end()
                g.attach(1, FIGHTING).do(UseAttack(1, 0))
                done = self.coins(g, side).do(UseAttack(0, 1)).answer_all().state
                at = position(done.log, kind="attack")
                self.assertEqual([sum(e["kind"] == k for e in done.log[at:]) for k in ("damage", "return_in_play_to_hand")], [damage, 1])
                self.clean(done)
                if side is HD:  # 判定の記録がなければ、今までどおり見つける
                    bad = rewritten(done, lambda log: log.pop(position(log, kind="timed_damage_guard_check")))
                    self.assertTrue([p for p in log_problems(bad) if "手札にもどしたポケモン" in p])

    def test_copied_collapse_after_no_damage(self):
        """ミュウが「サイコデュープ」で「たおれこむ」を写し、抵抗力でダメージが 0 になる。規約の記録は、写したワザと合う。"""
        g = Game((deck({MEW: 4, PSYCHIC: 30}), deck({SNORLAX: 4})), ((MEW, PSYCHIC, PSYCHIC, PSYCHIC, PSYCHIC), (SNORLAX,)), conventions=TR)
        g.place(0, MEW).place(1, SNORLAX).start().attach(0, PSYCHIC).end(2).attach(0, PSYCHIC).end(2).attach(0, PSYCHIC).end(2).attach(0, PSYCHIC).do(UseAttack(0, 1))
        done = g.answer_all().state
        record = position(done.log, kind="convention_applied", convention="PC-EFFECT-AFTER-NO-DAMAGE-APPLIES")
        self.assertEqual(done.log[record]["source"], f"{SNORLAX}#0")
        self.clean(done)
        bad = rewritten(done, lambda log: log[record].update(source=f"{MEW}#1"))  # 写したワザでなく、宣言したワザの記録
        self.assertTrue([p for p in log_problems(bad) if "「ダメージを与えた後」" in p])

    def test_energy_shock_on_energy_from_the_deck(self):
        """「エナジーショック」を受けたホウオウが、「もえあがる」で山札からエネルギーをつけてマヒになり、そのあとに山札を切る。"""
        g = Game((deck({ABRA: 4, KADABRA: 4, PSYCHIC: 30}), deck({HO_OH: 4, FIRE: 30})), ((ABRA, KADABRA, PSYCHIC, PSYCHIC), (HO_OH, FIRE)), conventions=TR)
        g.place(0, ABRA).place(1, HO_OH).start().attach(0, PSYCHIC).end().attach(1, FIRE).end().evolve(0, KADABRA).attach(0, PSYCHIC).do(UseAttack(0, 1))
        done = g.do(UseAttack(1, 0)).answer_all().state
        at = position(done.log, kind="attach_energy_from_deck")
        self.assertEqual([e["kind"] for e in done.log[at + 1:at + 4]], ["attach_status_triggered", "special_condition", "shuffle"])
        self.clean(done)
        bad = rewritten(done, lambda log: log.pop(at + 3))  # 山札を切らなければ、今までどおり見つける
        self.assertTrue([p for p in log_problems(bad) if "山札を切る処理（shuffle）がない" in p])


if __name__ == "__main__":
    unittest.main()
