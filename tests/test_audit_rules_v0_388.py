"""v0.388（docs/audit-rules-v0.388.md）: 0.387.0 の全デッキの対戦（2,144 局）の監査で出た指摘 11 局（7 種類）を直す。どれもエンジンの処理は正しく、監査の規則の側の抜けだった。
規則ごとに、正しい局に指摘が出ないことと、ログを書きかえると見つけることを確かめる。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, Retreat, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_play_convention_tr52_v0_331 as T52
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
G, P, W, F, R = H.GRASS, H.PSYCHIC, H.WATER, H.FIGHTING, H.FIRE
SET = "CS-KYUURA-PLAY-TR93@1"


def named(name: str) -> str:
    return next(i for i, d in load_card_pool().definitions.items() if d.name_ja == name and d.is_basic_pokemon)


NIDORAN, NIDORINA = named("ニドラン♀"), "ES3-002"  # ニドリーナ（なかまのちから）
R_SCYTHER, HITMONCHAN = "PMCG5-016", "neo4-070"  # R団のストライク（かげぶんしん）・エビワラー（かわす）
PIDGEY, PIDGEOTTO = named("ポッポ"), "ES3-032"  # ピジョン（そらをとぶ）
PONYTA = "PMCG4-013"  # ポニータ（ひのこ）
VILEPLUME, GLOOM = "SI-011", "neo1-008"  # ラフレシア（ごくらくかふん）
DITTO, MAGBY, MAGMAR = "PMCG3-042", "neo1-022", "PMCG1-020"  # ［へんしん］のメタモン・ブビィ（モクモク）・ブーバー（にげるエネルギー 2）
YANMA, PICHU, CHALLENGE = "neo2-011", "PF2-007", "PMCG4-058"  # ヤンヤンマ（しょうげきは）・ピチュー（ベイビィポケモン）・たたきつけろ!挑戦状


class AuditRulesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, audit=log_problems, word=""):
        self.assertTrue([p for p in audit(rewritten(state, change)) if word in p])

    def game(self, own, theirs, own_hand, their_hand):
        return Game((deck(own), deck(theirs)), (own_hand, their_hand), conventions=SET)

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g

    def test_damage_dodged_by_double_team(self):
        """「なかまのちから」のダメージを、「かげぶんしん」の「うら」で受けない。"""
        g = self.game({NIDORAN: 4, NIDORINA: 4, G: 20}, {R_SCYTHER: 4, G: 20}, (NIDORAN, NIDORINA, G, G), (R_SCYTHER, G))
        g.place(0, NIDORAN).place(1, R_SCYTHER).start().attach(0, G).end().attach(1, G).end().evolve(0, NIDORINA).attach(0, G).end().do(UseAttack(1, 0))
        done = self.coins(g, TL).do(UseAttack(0, 0)).state
        at = position(done.log, kind="damage_guard_check")
        self.assertFalse(done.log[at]["received"])
        self.clean(done)
        self.found(done, lambda log: log.pop(at), word="個（1 個のはず）")

    def test_damage_dodged_by_a_timed_coin(self):
        """「そらをとぶ」のダメージを、「かわす」の「おもて」で受けない。"""
        g = self.game({PIDGEY: 4, PIDGEOTTO: 4}, {HITMONCHAN: 4, F: 20}, (PIDGEY, PIDGEOTTO, W, W, W), (HITMONCHAN, F))
        g.place(0, PIDGEY).place(1, HITMONCHAN).start().attach(0).end().attach(1, F).end().attach(0).end(2).evolve(0, PIDGEOTTO).attach(0).end()
        g.do(UseAttack(1, 0))
        done = self.coins(g, HD, HD).do(UseAttack(0, 1)).state
        at = position(done.log, kind="timed_damage_guard_check")
        self.assertFalse(done.log[at]["received"])
        self.clean(done)
        self.found(done, lambda log: log.pop(at), word="個（1 個のはず）")

    def test_attack_check_before_the_energy_discard(self):
        """ワザを使うときのコイン（えんまく）の「うら」で失敗した「ひのこ」は、エネルギーをトラッシュしない。"""
        smoker = T52.SMOKE[0]
        g = self.game({PONYTA: 4, R: 20}, {smoker: 4, W: 12}, (PONYTA, R, R), (smoker, W, W))
        g.place(0, PONYTA).place(1, smoker).start().attach(0, R).end().attach(1, W).end().attach(0, R).end().attach(1, W).do(UseAttack(1, T52.SMOKE[2]))
        done = self.coins(g, TL).do(UseAttack(0, 0)).state
        at = position(done.log, kind="attack_failed")
        self.assertEqual(done.log[at]["reason"], "attack_check")
        self.assertNotIn("discard_energy", [e["kind"] for e in done.log])
        self.clean(done)
        self.found(done, lambda log: log.pop(at), word="エネルギーのトラッシュが 0 回")

    def pollen(self, choose):
        """控え（20）とラフレシア（40）にダメージカウンター。「おもて」の「ごくらくかふん」。"""
        state = H.build_test_state([{"active": {"card": VILEPLUME, "evolved_from": ["neo1-001", GLOOM], "energy": [G], "damage": 40}, "bench": [{"card": H.CHANSEY, "damage": 20}]},
                                    {"active": H.CHANSEY}], turn_number=7)
        state = apply_command(under(H.with_coin_results(state, HD), tr(93)), UseAttack(0, 0))
        while state.decision is not None:
            d = state.decision
            table = d.context_value("table")
            state = apply_command(state, ResolveDecision(0, d.id, (d.options[0] if table is None else table.index(choose),)))
        return state

    def test_paradise_pollen_with_nothing_from_the_user(self):
        """「ごくらくかふん」で、自分からは 0 個、控えからは 1 個をとりのぞく。"""
        done = self.pollen((1, 0))
        at = position(done.log, kind="convention_applied")
        bench, user = done.players[0].bench[0], done.players[0].active
        self.assertEqual([done.log[at + 1][k] for k in ("kind", "counters", "pokemon_id")], ["attack_heal", 1, bench.pokemon_id])
        self.assertEqual(s2a_problems(done), [])
        self.found(done, lambda log: log[at + 1].update(player=1), s2a_problems)
        self.found(done, lambda log: log[at + 1].update(pokemon=user.card), s2a_problems)
        self.found(done, lambda log: log.insert(at + 2, {**log[at + 1], "pokemon": user.card, "pokemon_id": user.pokemon_id}), s2a_problems)

    def test_retreat_of_ditto_while_the_powers_are_stopped(self):
        """「モクモク」で［へんしん］が止まっているメタモンは、メタモンのにげるエネルギー（1）でにげる。"""
        g = self.game({DITTO: 4, H.CHANSEY: 4, P: 20}, {MAGBY: 4, MAGMAR: 4}, (DITTO, H.CHANSEY, P, P), (MAGBY, MAGMAR))
        g.place(0, DITTO, (H.CHANSEY,)).place(1, MAGBY).start().attach(0, P).end(2).attach(0, P)
        self.coins(g, HD).do(UseAttack(0, 0)).evolve(1, MAGMAR).end()
        user = g.active(0)
        done = g.do(Retreat(0, (user.energy[0],), g.state.players[0].bench[0].card)).state
        at = position(done.log, kind="retreat")
        self.assertEqual(len(done.log[at]["discarded"]), 1)
        self.clean(done)
        self.found(done, lambda log: log[at].update(discarded=tuple(user.energy)), word="にげるエネルギーの範囲 1〜1")

    def test_shock_wave_against_a_barrier(self):
        """「そらをとぶ」で効果を受けない相手は、「しょうげきは」の入れ替えも受けない。"""
        g = self.game({YANMA: 4, G: 20}, {PIDGEY: 4, PIDGEOTTO: 4, H.CHANSEY: 4}, (YANMA, G), (PIDGEY, PIDGEOTTO, H.CHANSEY, W, W))
        g.place(0, YANMA).place(1, PIDGEY, (H.CHANSEY,)).start().attach(0, G).end().attach(1).end(2).evolve(1, PIDGEOTTO).attach(1).end(2).attach(1)
        self.coins(g, HD).do(UseAttack(1, 1))
        done = self.coins(g, HD).do(UseAttack(0, 0)).state
        at = position(done.log, kind="effect_prevented", element="forced_switch")
        self.clean(done)
        self.found(done, lambda log: log.pop(at), word="入れ替え")
        self.found(done, lambda log: log[at].update(pokemon_id=done.players[1].bench[0].pokemon_id), word="入れ替え")

    def test_challenge_with_a_baby_pokemon(self):
        """「たたきつけろ!挑戦状」は「ポケモンカード(進化カード以外)」を選ぶので、ベイビィポケモンも選べる。"""
        g = self.game({H.CHANSEY: 4, PICHU: 4, CHALLENGE: 4}, {H.CHANSEY: 4}, (H.CHANSEY, CHALLENGE), (H.CHANSEY,)).place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        g.trainer(0, CHALLENGE).answer((1,))
        baby = next(u for u in g.state.decision.options if g.state.cards[u].card_id == PICHU)
        g.answer((baby,)).answer_all()
        done = g.state
        at = position(done.log, kind="face_down_bench", player=0)
        self.assertEqual(done.log[at]["cards"], (baby,))
        self.clean(done)
        water = next(u for u in done.players[0].deck if done.cards[u].card_id == W)
        self.found(done, lambda log: log[at].update(cards=(water,)), word="挑戦状でうらにして出したカード")


if __name__ == "__main__":
    unittest.main()
