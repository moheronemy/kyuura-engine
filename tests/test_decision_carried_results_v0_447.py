"""v0.447（docs/decision-carried-results-v0.447.md）: ワザの要素のあいだの決定（［ぶんれつ］・［だつりょくえき］・［にげこむ］・［やけのこり］）のあとの要素が、前の要素の結果を読める。
v0.446 までは、「ポイズンパワー」が内部エラーになり、「ベトベトハンド」「からめとる」がどく・マヒを黙って省いていた。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import snapshot as S
from kyuura_engine.cards import load_card_pool
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES, contract
from kyuura_engine.resolution import programs as P
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.convention_checks import snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems
from tests.test_burst_magma_pool_v0_435 import MAGCARGO, slugma

HD = CoinSide.HEADS
G, F, W = H.GRASS, H.FIRE, H.WATER
POWER = UseAttack(0, 1)  # キョウのアーボックの「ポイズンパワー」


def below(card):
    """``card`` の進化元のカード。"""
    pool = load_card_pool().definitions
    return next(i for i, d in sorted(pool.items()) if d.name_ja == pool[card].evolves_from and d.supported)


def arbok(opponent, *, poison=10, bench=(H.CHANSEY,), deck=None, coins=()):
    """プレイヤー 0 のキョウのアーボック（どくの量 ``poison``。0 ならどくではない）。"""
    status = {"poison": poison} if poison else {}
    state = H.build_test_state([{"active": {"card": H.KOGAS_ARBOK, "evolved_from": H.KOGAS_EKANS, "energy": [G, G], **status}, "bench": [H.RATTATA], "deck": [W] * 8},
                                {"active": opponent, "bench": list(bench), "deck": list(deck or [W] * 8)}], turn_number=7, current_player=0)
    return under(H.with_coin_results(state, *coins) if coins else state, tr(133))


def magcargo(card, energy, **extra):
    """プレイヤー 0 の ``card`` の前に、``energy`` のついたマグカルゴ。"""
    state = H.build_test_state([{"active": {"card": card, "energy": [G] * 3, **extra}, "bench": [H.RATTATA], "deck": [W] * 8},
                                {"active": {"card": MAGCARGO, "evolved_from": slugma(), "energy": list(energy)}, "bench": [H.CHANSEY, H.RATTATA], "deck": [W] * 8}],
                               turn_number=7, current_player=0)
    return H.with_coin_results(state, HD)


def choose(state, *options):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, options))


class CarriedResultsTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        again = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state
        self.assertEqual(snap(again), snap(state))
        return again

    def poisoned(self, state, pokemon_id):
        self.assertEqual([(e["pokemon_id"], e["condition"]) for e in state.log if e["kind"] == "special_condition"], [(pokemon_id, "poison")])

    def test_poison_power_after_split(self):
        """対戦で止まった場面: ドガースの［ぶんれつ］に、出す・出さないのどちらで答えても、続けてどくになる。"""
        for taken in (True, False):
            for mode in PREFLIGHT_MODES:
                with self.subTest(taken=taken, mode=mode):
                    state = arbok(H.KOFFING_ES2, deck=[H.KOFFING_ES2, W, W])
                    target = state.players[1].active.pokemon_id
                    asked = H.apply_kernel(state, POWER, preflight=mode)
                    self.assertEqual((asked.decision.kind, asked.decision.context_value("checked_results")), (P.SPLIT_FROM_DECK, (("self_status", 1),)))
                    done = choose(self.audited(asked), *(asked.decision.options[:1] if taken else ()))
                    self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [40])
                    self.assertEqual(sum(e["kind"] == "bench_from_deck" for e in done.log), int(taken))
                    self.poisoned(done, target)
                    self.audited(done)

    def test_poison_power_without_poison(self):
        """自分がどくでなければ、決定のあとも相手をどくにしない（確かめの結果は偽のまま運ぶ）。"""
        asked = apply_command(arbok(H.KOFFING_ES2, poison=0, deck=[H.KOFFING_ES2, W, W]), POWER)
        self.assertEqual(asked.decision.context_value("checked_results"), (("self_status", 0),))
        done = choose(self.audited(asked), *asked.decision.options[:1])
        self.assertEqual([e for e in done.log if e["kind"] == "special_condition"], [])
        self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [20])
        self.audited(done)

    def test_poison_power_after_energy_drain(self):
        """キョウのベトベトンの［だつりょくえき］の「おもて」でトラッシュするカードを選んだあとも、どくになる。"""
        muk = {"card": H.KOGAS_MUK, "evolved_from": H.KOGAS_GRIMER}
        state = arbok(muk, coins=(HD,))
        asked = apply_command(state, POWER)
        self.assertEqual(asked.decision.kind, P.ENERGY_DRAIN_DISCARD)
        done = choose(self.audited(asked), asked.decision.options[0])
        self.poisoned(done, state.players[1].active.pokemon_id)
        self.assertEqual(len(done.players[0].active.energy), 1)
        self.audited(done)

    def test_poison_power_after_flee(self):
        """カスミのドククラゲの［にげこむ］: 入れ替えなければどくになり、入れ替えればそのワザの残りの効果を受けない。"""
        tentacruel = {"card": H.MISTYS_TENTACRUEL, "evolved_from": H.MISTYS_TENTACOOL}
        for fled in (False, True):
            with self.subTest(fled=fled):
                state = arbok(tentacruel)
                target = state.players[1].active.pokemon_id
                asked = apply_command(state, POWER)
                self.assertEqual(asked.decision.kind, P.REACTION_SWITCH)
                done = choose(self.audited(asked), *(asked.decision.options[:1] if fled else ()))
                if fled:
                    self.assertEqual([e for e in done.log if e["kind"] == "special_condition"], [])
                else:
                    self.poisoned(done, target)
                self.audited(done)

    def test_new_active_gets_the_condition_after_magma_pool(self):
        """入れ替えのあとの［やけのこり］で、つけ替えるカードを選ぶ決定をはさんでも、新しい対戦ポケモンが、はさまないときと同じ特殊状態になる。"""
        for card, extra, condition in ((H.KOGAS_GRIMER, {}, "poison"), (H.DARK_ARIADOS_NEO4, {"evolved_from": below(H.DARK_ARIADOS_NEO4)}, "paralysis")):
            for energy, asks in (((F,), False), ((F, F), True)):
                with self.subTest(card=card, asks=asks):
                    state = apply_command(magcargo(card, energy, **extra), UseAttack(0, 0))
                    state = choose(self.audited(state), state.decision.options[0])
                    self.assertEqual(state.decision is not None, asks)
                    if asks:
                        self.assertEqual(state.decision.kind, P.MAGMA_POOL_ENERGY)
                        state = choose(self.audited(state), state.decision.options[0])
                    self.assertEqual([(e["pokemon_id"], e["condition"]) for e in state.log if e["kind"] == "special_condition"],
                                     [(state.players[1].active.pokemon_id, condition)])
                    self.assertEqual(len(state.players[1].active.energy), 1)
                    self.audited(state)

    def test_decisions_that_read_nothing_keep_their_form(self):
        """あとの要素が読まない結果は、続きの情報に書かない（決定の形は今までどおり）。"""
        state = H.build_test_state([{"active": {"card": H.PIKACHU, "energy": [H.LIGHTNING] * 2}, "bench": [H.RATTATA]},
                                    {"active": H.KOFFING_ES2, "bench": [H.CHANSEY], "deck": [H.KOFFING_ES2, W]}], turn_number=7, current_player=0)
        asked = apply_command(state, UseAttack(0, 0))
        self.assertEqual(asked.decision.kind, P.SPLIT_FROM_DECK)
        self.assertEqual([k for k, _ in asked.decision.context if k in ("checked_results", "switched_results", "damage_results")], [])

    def test_every_attack_reads_only_carried_results(self):
        """登録されているすべてのワザ: 相手へのダメージ・入れ替えのあとの要素が読む前の結果は、続きの情報で運ぶ種類だけ。"""
        registry = H.build_test_state([{"active": H.RATTATA}, {"active": H.RATTATA}]).effects
        carried = {"Damage", "TargetDamage", "ForceSwitch", "SelfStatusCheck", "ChooseTarget", "ChooseColor", "ChooseOpponentBench"}
        coins = {"Coin", "CoinPerOpponentPokemon", "FailOnAllTails"}  # ``fs.coins``（v0.31 から運ぶ）
        # 決定の出る時点（最初のダメージ以外の要素の前）より前の結果を、ダメージの要素か、決定の出ない位置の要素だけが読む
        safe = {("neo4-025", 0), ("PF1-006", 0), ("ES3-031", 0)}
        checked = set()
        for key in registry.attack_keys():
            program = contract.program_for(registry.attack_entry(key.card_id, key.attack_index).effect)
            for at in range(1, len(program)):
                if not any(e.phase is P.Phase.DAMAGE or isinstance(e, P.ForceSwitch) for e in program[:at]):
                    continue
                later = P._read_names(program[at:])
                for element in program[:at]:
                    if getattr(element, "name", None) in later and type(element).__name__ not in carried | coins:
                        checked.add((key.card_id, key.attack_index))
        self.assertEqual(checked, safe)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 自分をどくにしたアーボックが、ドガースに「ポイズンパワー」。"""
        g = Game((deck({H.KOGAS_EKANS: 4, H.KOGAS_ARBOK: 4, G: 12}), deck({H.KOFFING_ES2: 4})), ((H.KOGAS_EKANS, H.KOGAS_ARBOK, G, G), (H.KOFFING_ES2,)), conventions="CS-KYUURA-PLAY-TR133@1")
        g.place(0, H.KOGAS_EKANS).place(1, H.KOFFING_ES2).start().attach(0, G).end(2).evolve(0, H.KOGAS_ARBOK).attach(0, G).do(UseAttack(0, 0)).end().do(UseAttack(0, 1))
        self.assertEqual(g.state.decision.kind, P.SPLIT_FROM_DECK)
        while g.state.decision is not None:
            g.do(ResolveDecision(g.state.decision.player, g.state.decision.id, g.state.decision.options[:1]))
        self.assertIn("poison", [e.get("condition") for e in g.state.log if e["kind"] == "special_condition" and e["player"] == 1])
        self.assertEqual(log_problems(g.state), [])
        self.audited(g.state)


if __name__ == "__main__":
    unittest.main()
