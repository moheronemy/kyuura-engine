"""v0.516（docs/play-convention-tr150-v0.516.md）: ワザの効果で変わる「受けるダメージ」を、特殊能力のダメージにも当てはめる（DB1・IF1・GN1・TD1）プレイ用の続行規約
PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1（開発用の集合 CS-KYUURA-PLAY-TR150@1）。

利用者の決定（2026-12-27。決定用の一覧 docs/play-stop-decision-sheet-v0.515.md の AB1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_play_convention_tr121_v0_430 as T121
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

DB1, IF1, GN1, TD1 = "UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE", "UNRESOLVED_INFLATE_NON_ATTACK_DAMAGE", "UNRESOLVED_GROWL_NON_ATTACK_DAMAGE", "UNRESOLVED_TRAINER_DAMAGE_REDUCTION"
MT1, HD, TL, W = "UNRESOLVED_METAL_ENERGY_POWER_ORDER", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
POOL = load_card_pool().definitions
ZUBAT, GOLBAT, ELEKID, METAL = "ES1-008", "PMCG4-009", "neo1-044", "NIP1X-010"
KINGLER, WIGGLY, PIKACHU = "ES3-014", "ES1-027", "PR1-001"
ENERGY = {"water": W, "psychic": H.PSYCHIC, "grass": H.GRASS, "fighting": H.FIGHTING, "fire": "PMCG1-098", "lightning": "PMCG1-100"}
# 前の番に使うワザ（カード → ワザの名前, ［こっそりかみつく］の 10 を受けたときの量）
REDUCED = {WIGGLY: ("ふくらむ", 0), "neo4-085": ("ふくらむ", 0), "PMCG2-044": ("ちいさくなる", 0), "PMCG6-060": ("あながくれ", 0), "PMCG5-012": ("リフレクター", 0), "PMCG1-054": ("かたくなる", 0),
           "neo2-006": ("かたくなる", 0)}
LIMITED = {"PMCG6-066": "バリアアタック", "GD6-013": "バリアアタック"}


def below(card):
    found, name = [], POOL[card].evolves_from
    while name:
        under_ = next(c for c, d in sorted(POOL.items()) if d.name_ja == name and d.supported)
        found.insert(0, under_)
        name = POOL[under_].evolves_from
    return {"evolved_from": found} if found else {}


def used(key, card, name, side1, extra=()):
    """プレイヤー 0 の ``card`` がワザ ``name`` を使ったあとの、プレイヤー 1 の番。"""
    index = next(i for i, a in enumerate(POOL[card].attacks) if a.name_ja == name)
    energy = [ENERGY.get(c.value, W) for c in POOL[card].attacks[index].cost]
    state = H.build_test_state([{"active": {"card": card, "energy": [*energy, *extra], **below(card)}, "bench": [H.CHANSEY], "deck": [W] * 8}, {**side1, "deck": [W] * 8}], turn_number=7)
    return apply_command(under(state, key), UseAttack(0, index))


def golbat(key, card=KINGLER, name="もろばバサミ", extra=()):
    """わるいゴルバットに進化して［こっそりかみつく］を使い、選ぶポケモンを聞いている盤面。"""
    state = used(key, card, name, {"active": H.CHANSEY, "bench": [ZUBAT], "hand": [GOLBAT]}, extra)
    side = state.players[1]
    state = apply_command(state, EvolvePokemon(1, H.uids(state, 1, "hand", GOLBAT)[0], side.bench[0].pokemon_id))
    return apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[:1]))


def bite(state):
    return ResolveDecision(1, state.decision.id, (state.players[0].active.pokemon_id,))


def elekid(key, *sides):
    """「なきごえ」を受けたエレキッドの番。"""
    state = used(key, PIKACHU, "なきごえ", {"active": ELEKID, "bench": [H.CHANSEY]})
    return H.with_coin_results(state, *sides) if sides else state


def punch(state):
    return UsePokemonPower(1, state.players[1].active.pokemon_id, 0)


class ReceivedDamageEffectsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 150, "0.516.0", "PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE", (DB1, IF1, GN1, TD1)
    REPLACES, PATHS = T121.TrainerDamageReducedTest.CONV, ("doubled", "reduced", "growled")
    DOC, SHEET, CARDS = "play-convention-tr150-v0.516", "play-stop-decision-sheet-v0.515.md", (KINGLER, GOLBAT, ELEKID)

    def stops(self):
        new = tr(150)
        return [("doubled", golbat, bite(golbat(new)), DB1), ("reduced", lambda key: golbat(key, WIGGLY, "ふくらむ"), bite(golbat(new, WIGGLY, "ふくらむ")), IF1),
                ("growled", elekid, punch(elekid(new)), GN1), ("trainer", lambda key: T121.board(key, KINGLER), T121.dig(T121.board(new, KINGLER)), TD1)]

    def bitten(self, key, card, name, extra=()):
        state = golbat(key, card, name, extra)
        done = apply_command(state, bite(state))
        hit = done.log[position(done.log, kind="power_damage")]
        self.assertEqual(hit["amount"], done.players[0].active.damage - state.players[0].active.damage if done.players[0].active else hit["amount"])
        self.audited(done)
        return done, hit

    def test_doubled(self):
        done, hit = self.bitten(tr(150), KINGLER, "もろばバサミ")
        self.assertEqual((hit["amount"], hit["amount_before"], [m[1] for m in hit["received_modifiers"]]), (20, 10, ["multiply"]))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("code", "player", "target_owner", "pokemon_id", "amount")], [DB1, 1, 0, done.players[0].active.pokemon_id, 20])

    def test_reduced(self):
        for card, (name, amount) in REDUCED.items():
            with self.subTest(card=card):
                done, hit = self.bitten(tr(150), card, name)
                self.assertEqual((hit["amount"], hit["amount_before"], [r["code"] for r in records(done, self.CONV)]), (amount, 10, [IF1]))
                if card != WIGGLY:  # 今までの集合では、止めずに当てはめない
                    old, plain = self.bitten(tr(149), card, name)
                    self.assertEqual((plain["amount"], "received_modifiers" in plain, records(old, self.CONV)), (10, False, []))

    def test_effects_limited_to_attacks_and_no_effect_are_unchanged(self):
        for card, name in LIMITED.items():
            with self.subTest(card=card):
                (old, a), (new, b) = (self.bitten(tr(n), card, name) for n in (149, 150))
                self.assertEqual(a["amount"], 10)
                self.assertEqual([dict(e) for e in old.log], [dict(e) for e in new.log])
        logs = []
        for n in (149, 150):  # 効果のない控えを選ぶ
            state = golbat(tr(n))
            logs.append([dict(e) for e in apply_command(state, ResolveDecision(1, state.decision.id, (state.players[0].bench[0].pokemon_id,))).log])
        self.assertEqual(*logs)

    def test_growled(self):
        for side, amount in ((HD, 10), (TL, 0)):
            with self.subTest(side=side):
                state = elekid(tr(150), side)
                before = state.players[0].active.damage
                done = apply_command(state, punch(state))
                self.assertEqual(done.players[0].active.damage - before, amount)
                self.assertEqual([(r["code"], r["amount"]) for r in records(done, self.CONV)], [(GN1, 10)] if side is HD else [])
                self.audited(done)

    def test_metal_energy_order_still_stops(self):
        """2 倍と鋼エネルギーの「-10」は、順番で 10 か 0 か変わる。"""
        state = golbat(tr(150), extra=(METAL,))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, bite(state))
        self.assertEqual(caught.exception.code, MT1)
        _, hit = self.bitten(tr(150), WIGGLY, "ふくらむ", (METAL,))  # どちらの順番でも 0
        self.assertEqual(hit["amount"], 0)

    def test_trainer_damage(self):
        state = T121.board(tr(150), KINGLER)
        before = state.players[1].active.damage
        done = apply_command(state, T121.dig(state))
        self.assertEqual(done.players[1].active.damage - before, 20)
        self.assertEqual([(r["code"], r["amount"]) for r in records(done, self.CONV)], [(TD1, 20)])
        self.audited(done)
        for card in (WIGGLY, "PMCG2-044", "PMCG3-035", "PMCG6-066"):  # v0.430 の場面は、規約の名前のほかは同じログ
            with self.subTest(card=card):
                logs = []
                for n in (149, 150):
                    state = T121.board(tr(n), card)
                    log = [dict(e) for e in apply_command(state, T121.dig(state)).log]
                    logs.append([{k: v for k, v in e.items() if k != "convention"} for e in log])
                self.assertEqual(*logs)

    def game(self, trainer=False):
        """正式な対戦開始からの局: 「ちいさくなる」を使ったベトベターに、［こっそりかみつく］の 10。"""
        grimer = "PMCG3-003"
        index = next(i for i, a in enumerate(POOL[grimer].attacks) if a.name_ja == "ちいさくなる")
        energy = ENERGY.get(POOL[grimer].attacks[index].cost[0].value, W)
        g = Game((deck({grimer: 4, energy: 8}), deck({ZUBAT: 4, GOLBAT: 4})), ((grimer, energy), (ZUBAT, GOLBAT)), conventions="CS-KYUURA-PLAY-TR150@1")
        g.place(0, grimer).place(1, ZUBAT).start().attach(0, energy).end().end().do(UseAttack(0, index)).evolve(1, GOLBAT).answer_all()
        return g.end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((len(records(done, self.CONV)), done.players[0].active.damage), (1, 0))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at, hit = position(done.log, convention=self.CONV), position(done.log, kind="power_damage")
        changes = (("source", lambda log: log[at].update(source="PMCG4-009@power1")), ("pokemon", lambda log: log[at].update(pokemon_id=99)), ("owner", lambda log: log[at].update(target_owner=1)),
                   ("amount", lambda log: log[at].update(amount=10)), ("code", lambda log: log[at].update(scene=DB1, code=DB1)), ("damage", lambda log: log[hit].update(amount=10, total_damage=10)),
                   ("not_applied", lambda log: [log[hit].pop(k) for k in ("amount_before", "received_modifiers")]), ("modifier", lambda log: log[hit].update(received_modifiers=((0, "multiply", None, 2),))))
        for label, change in changes:
            with self.subTest(label=label):
                bad = rewritten(done, change)
                self.assertTrue(s2a_problems(bad) + log_problems(bad))


if __name__ == "__main__":
    unittest.main()
