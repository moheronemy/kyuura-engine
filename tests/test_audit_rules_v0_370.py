"""v0.370（docs/audit-rules-v0.370.md）: 0.369.0 の全デッキの対戦（2,144 局）の監査で出た指摘 12 件（10 種類）を直す。どれもエンジンの処理は正しく、監査の規則の側の抜けだった。
規則ごとに、正しい局に指摘が出ないことと、ログを書きかえると見つけることを確かめる。"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_play_convention_tr42_v0_292 as T42
from tests import test_play_convention_tr52_v0_331 as T52
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import _power_coin_follows, log_problems, observation_problems, s2a_problems

HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
G, P, W, L = H.GRASS, H.PSYCHIC, H.WATER, H.LIGHTNING
SET = "CS-KYUURA-PLAY-TR77@1"
FERALIGATR, CROCONAW, TOTODILE = "neo1-033", "neo1-030", next(i for i, d in load_card_pool().definitions.items() if d.name_ja == "ワニノコ")  # オーダイル（［あばれんぼう］）
UNOWN_A = "neo2-030"  # アンノーンA（［ANGER］）
G_MEOWTH, G_PERSIAN, GIOVANNI = "PMCG6-063", "PMCG6-071", "PMCG6-095"  # サカキのニャース・ペルシアン（［ボスをよぶ］）・サカキ
PINECO, FORRETRESS, SHELLDER = "neo4-005", "neo4-008", "PMCG3-012"  # クヌギダマ・わるいフォレトス（こうてつか）・シェルダー（こんらん）
ELEKID, DRATINI = "neo1-044", "PMCG5-063"  # エレキッド（［わんぱくパンチ］）・エリカのミニリュウ（［ふしぎなバリアー］）
LT_RATTATA, KAKUNA, WEEDLE = "PMCG5-056", "neo2-007", "neo2-002"  # マチスのコラッタ（きあいだめ）・コクーン（どくをだす）
GRIMER, GASTLY, HAUNTER = "ES2-002", "PMCG3-029", "PMCG3-030"  # ベトベター（ベトベトえき）・ゴースト（［とうめい］）
VILEPLUME, GLOOM = "SI-011", "neo1-008"  # ラフレシア（ごくらくかふん）


class AuditRulesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change, audit=log_problems):
        self.assertTrue(audit(rewritten(state, change)))

    def game(self, own, theirs, own_hand, their_hand):
        return Game((deck(own), deck(theirs)), (own_hand, their_hand), conventions=SET)

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g

    def test_rampage_with_a_short_deck(self):
        """［あばれんぼう］で山札が 5 枚より少ない: コインのあとに規約の記録、そのあとにトラッシュ。"""
        state = H.build_test_state([{"active": {"card": CROCONAW, "evolved_from": TOTODILE}, "hand": [FERALIGATR], "deck": [W] * 9}, {"active": H.CHANSEY, "deck": [W] * 3}], turn_number=7)
        state = under(H.with_coin_results(state, HD), tr(77))
        done = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", FERALIGATR)[0], state.players[0].active.pokemon_id))
        log = [dict(e) for e in done.log]
        at = position(log, kind="coin_flip")
        self.assertEqual([e["kind"] for e in log[at:at + 3]], ["coin_flip", "convention_applied", "power_discard_deck"])
        self.assertTrue(_power_coin_follows(done, log[at], log[at + 1]))
        for change in ({"target_owner": 0}, {"player": 1}, {"source": "neo1-030@power0"}, {"convention": "PC-STATED-CARDS-SHORT"}):
            self.assertFalse(_power_coin_follows(done, log[at], {**log[at + 1], **change}), change)
        self.assertEqual(s2a_problems(done), [])

    def test_anger_before_the_attack_check(self):
        """［ANGER］を使う記録は、ワザの宣言と手順 4 のコインのあいだにある。"""
        smoker = T52.SMOKE[0]
        g = self.game({UNOWN_A: 4, P: 12}, {smoker: 4, W: 12}, (UNOWN_A, P), (smoker, W, W))
        g.place(0, UNOWN_A).place(1, smoker).start().attach(0, P).end().attach(1, W).end(2).attach(1, W).do(UseAttack(1, T52.SMOKE[2]))
        self.coins(g, HD)
        done = g.do(UseAttack(0, 0, with_power=g.active(0).pokemon_id)).state
        kinds = [e["kind"] for e in done.log]
        at = kinds.index("group_attack_power")
        self.assertEqual(kinds[at - 1:at + 3], ["attack", "group_attack_power", "coin_flip", "attack_check"])
        self.clean(done)
        self.found(done, lambda log: [log.pop(at + 1), log.pop(at + 1)])

    def test_giovanni_on_the_first_turn(self):
        """「サカキ」は最初の番でも使える（進化はできない）。"""
        g = self.game({G_MEOWTH: 4, GIOVANNI: 4}, {H.CHANSEY: 4}, (G_MEOWTH, GIOVANNI), (H.CHANSEY,))
        done = g.place(0, G_MEOWTH).place(1, H.CHANSEY).start().trainer(0, GIOVANNI).answer().end().state
        self.assertEqual([e["turn"] for e in done.log if e["kind"] == "evolution_permission"], [1])
        self.clean(done)
        self.found(done, lambda log: log[position(log, kind="evolution_permission")].update(pokemon=done.players[1].active.card))

    def test_armor_up_against_the_confusion_damage(self):
        """「こうてつか」は、こんらんのダメージ（規約でワザのダメージとして計算）で残りHPがなくなったときもはたらく。"""
        g = self.game({PINECO: 4, FORRETRESS: 4, W: 8}, {SHELLDER: 4, W: 8}, (PINECO, FORRETRESS, W), (SHELLDER, W))
        g.place(0, PINECO).place(1, SHELLDER).start().attach(0).end(2).evolve(0, FORRETRESS).end().attach(1)
        self.coins(g, HD).do(UseAttack(1, 0))
        for own in ((TL,), (TL,), (HD, HD)):
            self.coins(g, *own).do(UseAttack(0, 0)).end()
        done = self.coins(g, TL).do(UseAttack(0, 0)).state
        self.assertEqual([e["kind"] for e in done.log if e["kind"] in ("confusion_damage", "knockout_survived", "knock_out")], ["confusion_damage"] * 3 + ["knockout_survived"])
        self.clean(done)
        self.found(done, lambda log: log[position(log, kind="knockout_survived")].update(attacker=1))
        self.found(done, lambda log: log.pop(position(log, kind="knockout_survived")))

    def pollen(self, choose):
        """控え（10）とラフレシア（40）にダメージカウンター。「おもて」の「ごくらくかふん」。"""
        state = H.build_test_state([{"active": {"card": VILEPLUME, "evolved_from": ["neo1-001", GLOOM], "energy": [G], "damage": 40}, "bench": [{"card": H.CHANSEY, "damage": 10}]},
                                    {"active": H.CHANSEY}], turn_number=7)
        state = apply_command(under(H.with_coin_results(state, HD), tr(77)), UseAttack(0, 0))
        while state.decision is not None:
            d = state.decision
            table = d.context_value("table")
            state = apply_command(state, ResolveDecision(0, d.id, (d.options[0] if table is None else table.index(choose),)))
        return state

    def test_paradise_pollen_with_nothing_from_the_bench(self):
        done = self.pollen((0, 2))
        at = position(done.log, kind="convention_applied")
        self.assertEqual((done.log[at + 1]["kind"], done.log[at + 1]["counters"]), ("attack_heal", 2))
        self.assertEqual(s2a_problems(done), [])
        self.found(done, lambda log: log[at + 1].update(player=1), s2a_problems)
        self.found(done, lambda log: log[at + 1].update(pokemon=done.players[0].bench[0].card), s2a_problems)
        both = self.pollen((1, 2))
        self.assertEqual((s2a_problems(both), [e for e in both.log if e["kind"] == "convention_applied"]), ([], []))

    def test_smoke_gas_with_the_ninja_trick_and_a_knock_out(self):
        """くもがくれガスで相手もきぜつし、変わり身の術もいっしょにもどる: 2 つの規約の記録が続く。"""
        state = T42.smoke_gas(tr(77))
        state.players[1].active.damage = E.max_hp(state, state.players[1].active) - 10  # 30 ダメージで残りHPがなくなる
        done = apply_command(H.with_coin_results(state, HD, HD), UseAttack(0, T42.SMOKE_GAS))
        while done.decision is not None and done.decision.resume == "attack":
            done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, ()))
        at = position(done.log, kind="return_in_play_to_deck")
        self.assertEqual([e["convention"] for e in done.log[at - 2:at]], ["PC-LEAVE-KNOCKOUT-ORDER", "PC-NINJA-TRICK-RETURNS-WITH-POKEMON"])
        self.assertEqual(s2a_problems(done), [])
        self.found(done, lambda log: log[at].update(pokemon_id=99), s2a_problems)
        self.found(done, lambda log: log[at - 1].update(pokemon_id=99), s2a_problems)

    def test_entry_power_with_an_empty_deck(self):
        """山札が 0 枚の番に進化させると、［ボスをよぶ］の使う機会はない。山札が残っているのに機会がなければ見つける。"""
        g = self.game({G_MEOWTH: 4, G_PERSIAN: 4}, {H.CHANSEY: 4}, (G_MEOWTH,), (H.CHANSEY,)).place(0, G_MEOWTH).place(1, H.CHANSEY).start()
        while g.state.players[0].deck:
            g.end()
        done = g.evolve(0, G_PERSIAN).end().state
        self.assertNotIn("entry_power_declined", [e["kind"] for e in done.log])
        self.clean(done)
        early = self.game({G_MEOWTH: 4, G_PERSIAN: 4}, {H.CHANSEY: 4}, (G_MEOWTH, G_PERSIAN), (H.CHANSEY,)).place(0, G_MEOWTH).place(1, H.CHANSEY).start().end(2).evolve(0, G_PERSIAN)
        early.answer(()).end()
        self.clean(early.state)
        self.found(early.state, lambda log: log.pop(position(log, kind="entry_power_declined")))
        self.found(early.end(2).state, lambda log: log.pop(position(log, kind="entry_power_declined")))

    def test_playful_punch_on_the_strange_barrier(self):
        """ベイビィポケモン（エレキッド）の特殊能力のダメージも、［ふしぎなバリアー］の「たねポケモンから」に当たる（ネオより前の説明）。"""
        g = self.game({ELEKID: 4}, {DRATINI: 4}, (ELEKID,), (DRATINI,)).place(0, ELEKID).place(1, DRATINI).start()
        done = self.coins(g, HD).do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).state
        at = position(done.log, kind="power_damage")
        self.assertEqual((done.log[at]["amount"], done.log[at]["amount_before"]), (10, 20))
        self.clean(done)
        self.found(done, lambda log: log[at].update(amount=20))
        self.found(done, lambda log: [log[at].pop(k) for k in ("amount_before", "received_modifiers")])

    def test_returned_damage_is_not_doubled(self):
        """「きあいだめ」で 2 倍になるのは「でんこうせっか」のダメージだけで、相手の「どくをだす」のダメージではない。"""
        g = self.game({LT_RATTATA: 4, H.CHANSEY: 4, W: 8}, {WEEDLE: 4, KAKUNA: 4, G: 12}, (LT_RATTATA, H.CHANSEY, W, W), (WEEDLE, KAKUNA, G, G))
        g.place(0, LT_RATTATA, (H.CHANSEY,)).place(1, WEEDLE).start().attach(0).end().attach(1, G).end().attach(0).end().evolve(1, KAKUNA).attach(1, G).end()
        g.do(UseAttack(0, 0)).do(UseAttack(1, 0))
        done = self.coins(g, TL).do(UseAttack(0, 1)).state
        amounts = [(e["player"], e["amount"]) for e in done.log if e["kind"] == "damage"]
        self.assertEqual(amounts, [(1, 20), (0, 10)])
        self.clean(done)
        first = next(i for i, e in enumerate(done.log) if e["kind"] == "damage")
        self.found(done, lambda log: log[first].pop("damage_multiplied"))

    def test_marker_after_the_transparency_coin(self):
        """「とうめい」のコインが「うら」なら、「ベトベトえき」のマーカーがのる。"""
        g = self.game({GRIMER: 4, G: 12}, {GASTLY: 4, HAUNTER: 4}, (GRIMER, G), (GASTLY, HAUNTER))
        g.place(0, GRIMER).place(1, GASTLY).start().attach(0, G).end(3).evolve(1, HAUNTER).end()
        done = self.coins(g, TL).do(UseAttack(0, 0)).state
        at = position(done.log, kind="marker_added")
        self.assertEqual(done.log[at - 1]["kind"], "evade_check")
        self.clean(done)
        self.found(done, lambda log: log.pop(at))


if __name__ == "__main__":
    unittest.main()
