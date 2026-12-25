"""v0.483（docs/play-convention-tr149-v0.483.md）: 「まきちらせ!ベトベトガス」を使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンの特殊能力は止まらない（LB2）プレイ用の続行規約
PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS@1（開発用の集合 CS-KYUURA-PLAY-TR149@1）。

利用者の決定（2026-12-26。決定用の一覧 docs/play-stop-decision-sheet-v0.482.md の AA1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayBasicToBench, PlayTrainer, ResolveDecision, Retreat, apply_command
from kyuura_engine import effects as E
from kyuura_engine.continuous import power_suppressed
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

LB2, GAS, W = "UNRESOLVED_LEGEND_BODY_GOOP_GAS", H.GOOP_GAS_ATTACK, H.WATER
SUICUNE, ENTEI, DEFENDER, GUST = "PF3-006", "PF3-005", H.DEFENDER, H.GUST
MUK = {"card": H.MUK, "evolved_from": H.GRIMER, "played_turn": 1, "evolved_turn": 5}
SPARED, STOPPED = "spared", "stopped"


def hand(state, card, player=0):
    return H.uids(state, player, "hand", card)[0]


def off(state, pokemon):
    return power_suppressed(state, state.card_def(pokemon.card).powers[0], pokemon)


def immune(state):
    return [pokemon.pokemon_id for _, pokemon in E.trainer_immune_pokemon(state)]


def board(key, active=H.CHANSEY, bench=(H.CHANSEY,), opponent=H.CHANSEY, opponent_bench=(H.CHANSEY,), cards=(GAS,), opponent_cards=()):
    """プレイヤー 0 の番。バトル場のポケモンには「にげる」ためのエネルギーをつける。"""
    mon = lambda x: x if isinstance(x, dict) else {"card": x, "energy": [W, W], "played_turn": 1}
    return under(H.build_test_state([{"active": mon(active), "bench": [mon(x) for x in bench], "hand": list(cards) + [W], "deck": [W] * 10},
                                     {"active": mon(opponent), "bench": [mon(x) for x in opponent_bench], "hand": list(opponent_cards) + [W], "deck": [W] * 10}], turn_number=7), key)


def play(state, card, player=0):
    return apply_command(state, PlayTrainer(player, hand(state, card, player)))


def retreat(state, player=0):
    side = state.players[player]
    cost = state.card_def(side.active.card).retreat_cost
    return apply_command(state, Retreat(player, tuple(side.active.energy)[:cost], side.bench[0].card))


def answer(state, *choice):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choice))


class LegendBodyGoopGasTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 149, "0.483.0", "PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS", (LB2,)
    PATHS, DOC, SHEET, CARDS = (SPARED, STOPPED), "play-convention-tr149-v0.483", "play-stop-decision-sheet-v0.482.md", (GAS, SUICUNE, ENTEI, "PF3-004")

    def noted(self, state):
        return [(e["player"], e["pokemon_id"], e["card"], e["element"]) for e in records(state, self.CONV)]

    def stops(self):
        own, theirs = (lambda key: board(key, active=SUICUNE)), (lambda key: board(key, opponent=ENTEI))
        both, muk = (lambda key: board(key, active=SUICUNE, opponent=ENTEI)), (lambda key: board(key, opponent=ENTEI, bench=(MUK,)))
        command = PlayTrainer(0, hand(own(tr(149)), GAS))
        out = lambda key: play(board(key, bench=(SUICUNE,), cards=(GAS, H.SWITCH)), GAS)
        s = out(tr(149))
        gust = lambda key: play(board(key, opponent_bench=(SUICUNE,), cards=(GAS, GUST)), GAS)
        g = gust(tr(149))
        side = s.players[0]
        return [("own", own, command, LB2), ("theirs", theirs, command, LB2), ("both", both, command, LB2), ("muk", muk, PlayTrainer(0, hand(muk(tr(149)), GAS)), LB2),
                ("retreat", out, Retreat(0, tuple(side.active.energy)[:s.card_def(side.active.card).retreat_cost], side.bench[0].card), LB2),
                ("switch", out, PlayTrainer(0, hand(s, H.SWITCH)), LB2), ("gust", gust, PlayTrainer(0, hand(g, GUST)), LB2)]

    def test_a_working_body_is_kept(self):
        """使った時にはたらいているポケモンだけが止まらない。ほかのポケモンは止まる。次の相手の番が終わると、全部もどる。"""
        for name, kw, kept in (("own", {"active": SUICUNE}, (0,)), ("theirs", {"opponent": ENTEI}, (1,)), ("both", {"active": SUICUNE, "opponent": ENTEI}, (0, 1))):
            with self.subTest(name=name):
                done = play(board(tr(149), bench=(H.MR_MIME, SUICUNE), opponent_bench=(H.MR_MIME,), **kw), GAS)
                legends = [done.players[p].active for p in kept]
                self.assertEqual([off(done, p) for p in legends], [False] * len(kept))
                self.assertEqual([off(done, p) for side in done.players for p in side.bench], [True] * 3)
                self.assertEqual(sorted(immune(done)), sorted(p.pokemon_id for p in legends))
                self.assertEqual(sorted(self.noted(done)), sorted((owner, p.pokemon_id, p.card, SPARED) for owner, p in zip(kept, legends, strict=True)))
                self.audited(done)
                ended = apply_command(apply_command(done, EndTurn(0)), EndTurn(1))
                self.assertEqual([off(ended, p) for side in ended.players for p in side.in_play() if ended.card_def(p.card).powers], [False] * (3 + len(kept)))
                self.assertEqual(self.noted(ended), self.noted(done))
                self.audited(ended)

    def test_trainers_do_not_affect_a_kept_body(self):
        """力が続くので、突風で動かず、ついているトレーナーはトラッシュする。"""
        done = play(board(tr(149), opponent=ENTEI, cards=(GAS, GUST, DEFENDER), active=SUICUNE), GAS)
        blown = play(done, GUST)
        blown = answer(blown, blown.decision.options[0]) if blown.decision else blown
        self.assertEqual(blown.players[1].active.pokemon_id, done.players[1].active.pokemon_id)
        guarded = play(blown, DEFENDER)
        guarded = answer(guarded, guarded.players[0].active.pokemon_id)
        self.assertEqual(guarded.players[0].active.trainers, [])
        self.audited(guarded)

    def test_a_body_hit_on_the_bench_stays_stopped(self):
        """控えで受けたポケモンは、バトル場に出ても止まったまま。トレーナーの効果を受け、効果が終わると力がもどって、ついているトレーナーをトラッシュする。"""
        start = play(board(tr(149), bench=(SUICUNE,), cards=(GAS, H.SWITCH, DEFENDER)), GAS)
        self.assertEqual(self.noted(start), [])
        swapped = play(start, H.SWITCH)
        for name, out in (("retreat", retreat(start)), ("switch", answer(swapped, swapped.decision.options[0]) if swapped.decision else swapped)):
            with self.subTest(name=name):
                body = out.players[0].active
                self.assertEqual((out.card_def(body.card).id, off(out, body), immune(out)), (SUICUNE, True, []))
                self.assertEqual(self.noted(out), [(0, body.pokemon_id, body.card, STOPPED)])
                self.audited(out)
                worn = play(out, DEFENDER)
                worn = answer(worn, body.pokemon_id)
                self.assertEqual(len(worn.players[0].active.trainers), 1)
                self.audited(worn)
                last = apply_command(worn, EndTurn(0))
                self.assertEqual((immune(last), self.noted(last)), ([], self.noted(out)))  # 記録は、効果 1 つにつき 1 回
                ended = apply_command(last, EndTurn(1))
                self.assertEqual((immune(ended), ended.players[0].active.trainers), ([body.pokemon_id], []))
                self.audited(ended)

    def test_gust_brings_out_a_stopped_body(self):
        start = play(board(tr(149), opponent_bench=(SUICUNE,), cards=(GAS, GUST)), GAS)
        out = play(start, GUST)
        out = answer(out, out.decision.options[0]) if out.decision else out
        body = out.players[1].active
        self.assertEqual(self.noted(out), [(1, body.pokemon_id, body.card, STOPPED)])
        self.audited(out)

    def test_a_kept_body_that_goes_back_and_returns(self):
        """バトル場で受けなかったポケモンは、控えにもどって、相手の番の終わりまでにまた出ても、力が続く。"""
        done = retreat(play(board(tr(149), active=SUICUNE, cards=(GAS,), opponent_cards=(GUST,)), GAS))
        body = done.players[0].bench[-1]
        self.assertEqual((done.card_def(body.card).id, off(done, body), immune(done)), (SUICUNE, False, []))
        out = play(apply_command(done, EndTurn(0)), GUST, 1)
        out = answer(out, out.decision.options[-1]) if out.decision else out
        self.assertEqual((out.players[0].active.pokemon_id, immune(out)), (body.pokemon_id, [body.pokemon_id]))
        self.assertEqual([e[3] for e in self.noted(out)], [SPARED])
        self.audited(out)

    def test_chemical_gas(self):
        """［かがくへんかガス］で力が消えている時に使うと、効果を受ける。"""
        done = play(board(tr(149), opponent=ENTEI, bench=(MUK,)), GAS)
        body = done.players[1].active
        self.assertEqual((self.noted(done), off(done, body), immune(done)), ([(1, body.pokemon_id, body.card, STOPPED)], True, []))
        self.audited(done)

    def test_ditto_copying_a_legend(self):
        """［へんしん］で相手のエンテイと同じカードになっているメタモンも、［でんせつのからだ］がはたらいているので、止まらない。相手が控えにいるだけなら、止まる。"""
        done = play(board(tr(149), active=H.DITTO, opponent=ENTEI), GAS)
        ditto, body = done.players[0].active, done.players[1].active
        self.assertEqual(sorted(self.noted(done)), sorted([(0, ditto.pokemon_id, ditto.card, SPARED), (1, body.pokemon_id, body.card, SPARED)]))
        self.assertEqual(E.max_hp(done, ditto), E.max_hp(done, body))
        self.audited(done)
        plain = play(board(tr(149), active=H.DITTO, opponent_bench=(ENTEI,)), GAS)
        self.assertEqual((self.noted(plain), off(plain, plain.players[0].active)), ([], True))
        self.audited(plain)

    def test_a_second_gas_is_decided_again(self):
        twice = lambda **kw: play(play(board(tr(149), cards=(GAS, GAS), **kw), GAS), GAS)
        kept = twice(active=SUICUNE)
        self.assertEqual(([e[3] for e in self.noted(kept)], off(kept, kept.players[0].active)), ([SPARED, SPARED], False))
        self.audited(kept)
        hit = play(retreat(play(board(tr(149), bench=(SUICUNE,), cards=(GAS, GAS)), GAS)), GAS)
        self.assertEqual(([e[3] for e in self.noted(hit)], off(hit, hit.players[0].active)), ([STOPPED, STOPPED], True))
        self.audited(hit)
        benched = play(retreat(play(board(tr(149), active=SUICUNE, cards=(GAS, GAS)), GAS)), GAS)
        self.assertEqual(([e[3] for e in self.noted(benched)], off(benched, benched.players[0].bench[-1])), ([SPARED], True))
        self.audited(benched)

    def test_other_cases_are_unchanged(self):
        """控えのままの場面と、使ったあとに場に出した場面は、TR148 と同じログ。"""
        logs = []
        for n in (148, 149):
            state = apply_command(play(board(tr(n), bench=(SUICUNE,)), GAS), EndTurn(0))
            entered = play(board(tr(n), bench=(), cards=(GAS, ENTEI)), GAS)
            out = retreat(apply_command(entered, PlayBasicToBench(0, hand(entered, ENTEI))))
            self.assertEqual(immune(out), [out.players[0].active.pokemon_id])
            logs.append([dict(e) for s in (state, out) for e in s.log])
        self.assertEqual(*logs)

    def game(self, bench_first):
        """正式な対戦開始からの局。プレイヤー 0 のスイクンがバトル場（``bench_first`` なら控え）にいる時に、プレイヤー 1 が使う。"""
        g = Game((deck({SUICUNE: 4, H.CHANSEY: 4}), deck({H.CHANSEY: 4, GAS: 4})), ((SUICUNE, H.CHANSEY, W), (H.CHANSEY, GAS)), conventions="CS-KYUURA-PLAY-TR149@1")
        first, second = (H.CHANSEY, SUICUNE) if bench_first else (SUICUNE, H.CHANSEY)
        g.place(0, first, (second,)).place(1, H.CHANSEY).start().attach(0).end().trainer(1, GAS).end()
        if bench_first:
            g.state = retreat(g.state)
        return g.end(2).state

    def test_audit_finds_rewritten_records(self):
        for bench_first, element in ((False, SPARED), (True, STOPPED)):
            with self.subTest(element=element):
                done = self.game(bench_first)
                self.assertEqual([e[3] for e in self.noted(done)], [element])
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
                at = position(done.log, kind="convention_applied", convention=self.CONV)
                other = next(p for p in done.players[0].in_play() if done.card_def(p.card).id == H.CHANSEY)
                for change in ({"player": 1}, {"pokemon_id": other.pokemon_id}, {"card": other.card}, {"element": STOPPED if element == SPARED else SPARED}, {"element": "enter"}):
                    self.assertTrue(log_problems(rewritten(done, lambda log, change=change: log[at].update(change))), change)
        done = self.game(False)
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="convention_applied", convention=self.CONV)))))


if __name__ == "__main__":
    unittest.main()
