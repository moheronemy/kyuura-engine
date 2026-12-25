"""v0.467（docs/play-convention-tr141-v0.467.md）: ［とうめい］のポケモンがいるときも、1 匹に 1 枚ずつのワザのコインを、先にすべて投げる（TS1）プレイ用の続行規約
PC-ALL-ATTACK-COINS-BEFORE-DAMAGE@1（開発用の集合 CS-KYUURA-PLAY-TR141@1）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, PlayBasicToBench, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TS1, T27 = "UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER", "UNRESOLVED_TRANSPARENCY_COIN_ORDER"
HD, TL, W = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
GASTLY, HAUNTER = "PMCG3-029", "PMCG3-030"
URSARING, CROBAT, ZAPDOS, TYRANITAR = ("neo4-096", 1), ("neo4-012", 0), ("PMCG3-026", 0), ("neo2-042", 1)
# ワザ: (下のカード, つけるエネルギー, ダメージ, 対象（相手のバトル場・相手の控え・自分のバトル場・自分の控え）)
ATTACKS = {URSARING: (["neo4-061"], [W, W], 20, "ABab"), CROBAT: (None, [H.GRASS] * 2, 10, "AB"), ZAPDOS: ([], [H.LIGHTNING] * 4, 20, "B"), TYRANITAR: (None, ["neo1-094"] * 2 + [W, W], 30, "Bb")}


def below(card):
    from kyuura_engine.cards import load_card_pool

    pool = load_card_pool().definitions
    name = pool[card].evolves_from
    if not name:
        return []
    lower = next(c for c, d in sorted(pool.items()) if d.name_ja == name and d.supported)
    return below(lower) + [lower]


def mon(card, **extra):
    lower = below(card)
    return {"card": card, **({"evolved_from": lower if len(lower) > 1 else lower[0]} if lower else {}), **extra}


GHOST = mon(HAUNTER)


def board(key, attack=URSARING, *sides, theirs=(GHOST, H.CHANSEY), mine=(H.CHANSEY,), active=H.CHANSEY):
    state = H.build_test_state([{"active": mon(attack[0], energy=ATTACKS[attack][1], damage=40), "bench": list(mine), "deck": [W] * 9}, {"active": active, "bench": list(theirs), "deck": [W] * 9}],
                               current_player=0, turn_number=9)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def use(attack=URSARING):
    return UseAttack(0, attack[1])


def targets(state, attack):
    me, them = state.players
    parts = {"A": [them.active], "B": them.bench, "a": [me.active], "b": me.bench}
    return [p.pokemon_id for part in ATTACKS[attack][3] for p in parts[part]]


class AllAttackCoinsFirstTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 141, "0.467.0", "PC-ALL-ATTACK-COINS-BEFORE-DAMAGE", (TS1,)
    DOC, SHEET, CARDS = "play-convention-tr141-v0.467", "play-stop-decision-sheet-v0.465.md", (URSARING[0], CROBAT[0], ZAPDOS[0], TYRANITAR[0], HAUNTER)

    def stops(self):
        return [(attack[0], lambda key, attack=attack: board(key, attack), use(attack), TS1) for attack in ATTACKS]

    def test_attack_coins_then_damage(self):
        for attack in ATTACKS:
            for face, evaded in ((HD, True), (HD, False), (TL, None)):
                with self.subTest(attack=attack, face=face, evaded=evaded):
                    plan = board(tr(141), attack)
                    pids = targets(plan, attack)
                    ghost = plan.players[1].bench[0].pokemon_id
                    faces = [face if pid == ghost else HD if i % 2 else TL for i, pid in enumerate(pids)]
                    state = board(tr(141), attack, *faces, *([] if evaded is None else [HD if evaded else TL]))
                    done = apply_command(state, use(attack))
                    log = [e for e in done.log[len(state.log):]]
                    start = next(i for i, e in enumerate(log) if e["kind"] == "convention_applied")
                    self.assertEqual({k: log[start][k] for k in ("player", "source", "pokemon_ids")}, {"player": 0, "source": f"{attack[0]}#{attack[1]}", "pokemon_ids": (ghost,)})
                    coins = [e for e in log[start + 1:] if e["kind"] == "coin_flip"]
                    self.assertEqual([[r for r in c["results"]] if "results" in c else c["result"] for c in coins[:len(pids)]], [f.value for f in faces])
                    result = next(e for e in log if e["kind"] in ("pokemon_coin_results", "bench_coin_results"))
                    self.assertEqual((list(result["targets"]), list(result["results"])), (pids, [f.value for f in faces]))
                    self.assertLess(log.index(result), min([i for i, e in enumerate(log) if i > start and e["kind"] in ("damage", "evade_check")] or [len(log)]))
                    self.assertEqual(len([e for e in log if e["kind"] == "evade_check"]), int(face is HD))
                    amount = ATTACKS[attack][2]
                    before = {p.pokemon_id: p.damage for side in state.players for p in side.in_play()}
                    hit = {pid for pid, f in zip(pids, faces) if f is HD and not (pid == ghost and evaded)}
                    for side in done.players:
                        for p in side.in_play():
                            if p.pokemon_id != state.players[0].active.pokemon_id and p.pokemon_id in pids:
                                self.assertEqual(p.damage - before[p.pokemon_id], amount if p.pokemon_id in hit else 0)
                    self.assertEqual(len(records(done, self.CONV)), 1)
                    self.audited(done)

    def test_haunter_in_other_places(self):
        """対戦ポケモンのゴースト・自分の控えのゴースト・同じ側の 2 匹。"""
        for name, options in (("active", {"active": GHOST, "theirs": (H.CHANSEY,)}), ("mine", {"theirs": (H.CHANSEY,), "mine": (GHOST, H.CHANSEY)}), ("two", {"theirs": (GHOST, GHOST, H.CHANSEY)})):
            with self.subTest(name=name):
                state = board(tr(141), **options)
                haunters = tuple(p.pokemon_id for i in (1, 0) for p in state.players[i].in_play() if state.cards[p.card].card_id == HAUNTER)
                self.assertRaises(UnsupportedError, apply_command, board(tr(140), **options), use())
                done = apply_command(H.with_coin_results(state, *[HD] * len(targets(state, URSARING)), *[TL] * len(haunters)), use())
                self.assertEqual([r["pokemon_ids"] for r in records(done, self.CONV)], [haunters])
                self.assertEqual({done.find_pokemon(pid)[1].damage for pid in haunters}, {20})
                self.audited(done)

    def test_large_boards_are_accepted(self):
        full = board(tr(141), theirs=(GHOST, *[H.CHANSEY] * 4), mine=[H.CHANSEY] * 5)
        done = apply_command(H.with_coin_results(full, *[HD] * 12, HD), use())
        self.assertEqual(sum(e["kind"] == "damage" for e in done.log), 11)
        self.audited(done)

    def test_owners_differ_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(141), mine=(GHOST, H.CHANSEY)), use())
        self.assertEqual(caught.exception.code, T27)

    def test_other_cases_are_unchanged(self):
        cases = {"last": {"attack": ZAPDOS, "theirs": (H.CHANSEY, GHOST)}, "none": {"theirs": (H.CHANSEY,)}, "asleep": {"active": mon(HAUNTER, sleep=True), "theirs": (H.CHANSEY,)}}
        for name, options in cases.items():
            attack = options.pop("attack", URSARING)
            for sides in ([HD] * 8, [TL] * 8):
                with self.subTest(name=name, sides=sides[0]):
                    done = [apply_command(board(tr(n), attack, *sides, **options), use(attack)) for n in (140, 141)]
                    self.assertEqual(*[[dict(e) for e in state.log] for state in done])
                    self.assertEqual(records(done[1], self.CONV), [])

    def game(self, *sides):
        """正式な対戦開始からの局: サンダーの「サンダーストーム」。相手の控えに、ゴーストとラッキーがいる。"""
        L = H.LIGHTNING
        g = Game((deck({ZAPDOS[0]: 4, L: 56}), deck({H.CHANSEY: 4, GASTLY: 4, HAUNTER: 4})), ((ZAPDOS[0], L, L, L), (H.CHANSEY, H.CHANSEY, GASTLY, HAUNTER)), conventions="CS-KYUURA-PLAY-TR141@1")
        g.place(0, ZAPDOS[0]).place(1, H.CHANSEY, (GASTLY, H.CHANSEY)).start()
        for turn in range(3):
            g.attach(0, L).end()
            if turn == 0:
                g.end()
                continue
            if turn == 1:
                g.do(EvolvePokemon(1, g.uid(1, HAUNTER), g.state.players[1].bench[0].pokemon_id))
            g.end()
        g.attach(0, L)
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(use(ZAPDOS)).end().state

    def test_log_audit_from_the_start(self):
        for sides in ((HD, TL, HD), (HD, HD, TL), (TL, HD)):
            with self.subTest(sides=sides):
                done = self.game(*sides)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game(HD, HD, TL)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        edit = lambda **fields: lambda log: log[at(log)].update(fields)

        def moved(log):
            log.insert(at(log) + 2, log.pop(at(log)))

        for label, change in (("player", edit(player=1)), ("source", edit(source="PMCG3-026#1")), ("pokemon", edit(pokemon_ids=(99,))), ("none", edit(pokemon_ids=())), ("late", moved),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("no_result", lambda log: log.pop(position(log, kind="bench_coin_results"))), ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
