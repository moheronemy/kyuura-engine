"""v0.311（docs/audit-evolution-song-v0.311.md）: ログの監査（``tests/log_audit.log_problems``）で、やさしいプクリン（neo4-090）の「しんかのうた」（おたがいのプレイヤーは、それぞれ、
のぞむなら、自分の場のポケモンを 1 匹選び、自分の山札の進化カードで進化させる）の進化の処理を、1 回のワザで 1 回までではなく、おたがいのプレイヤーが 1 回ずつとして確かめる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、「1 回のワザで evolve_from_deck_none が 2 回」が 11 件・5 局出た。どれも、おたがいの山札に進化カードがなかった「しんかのうた」。
エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: 3 番にプリンを進化させて「しんかのうた」を使う。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
JIGGLYPUFF, WIGGLYTUFF = "PMCG2-035", "neo4-090"
DECK0 = [JIGGLYPUFF] * 4 + [WIGGLYTUFF] * 4 + [H.WATER] * 52
KINDS = ("evolve", "evolve_from_deck_none", "each_player_declined")
NEEDLE = "しんかのうたで進化の処理をしたプレイヤー"


@functools.lru_cache(maxsize=None)
def song(both_evolve: bool, decline: bool = False):
    """3 番の「しんかのうた」のあと。``both_evolve`` なら、おたがいがプリンを選んで進化させる。そうでなければ、おたがいの選んだポケモンの進化カードがない。"""
    theirs = JIGGLYPUFF if both_evolve else H.CHANSEY
    deck1 = DECK0 if both_evolve else [H.CHANSEY] * 4 + [H.WATER] * 56

    def opening(state):
        hand = [state.cards[u].card_id for u in state.players[0].hand]
        return state.mulligan_rounds == () and hand.count(JIGGLYPUFF) >= 2 and WIGGLYTUFF in hand and H.WATER in hand \
            and theirs in [state.cards[u].card_id for u in state.players[1].hand]

    state = new_game(DECK0, deck1, H.find_seed(DECK0, deck1, opening, limit=40000), conventions="CS-KYUURA-PLAY-TR45@1")
    mine = H.uids(state, 0, "hand", JIGGLYPUFF)
    state = apply_command(state, PlaceStartingPokemon(0, mine[0], (mine[1],)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", theirs)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.WATER)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", WIGGLYTUFF)[0], state.players[0].active.pokemon_id))
    state = apply_command(state, UseAttack(0, 0))
    while state.decision is not None and state.turn_number == 3:
        d = state.decision
        choices = d.options[:d.max_choices]
        if d.kind == "evolution_song_pokemon":
            choices = () if decline and d.player == 1 else d.options[-1:] if both_evolve else d.options[:1]
        state = apply_command(state, ResolveDecision(d.player, d.id, choices))
    return state


def steps(state):
    return [(e["kind"], e["player"]) for e in state.log if e["kind"] in KINDS and e.get("effect")]


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, [i for i, e in enumerate(log) if e["kind"] in KINDS and e.get("effect")])
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class EvolutionSongAuditTest(unittest.TestCase):
    def test_engine_lets_each_player_evolve_once(self):
        """前提（エンジンの動作。v0.84 から変えていない）: ワザを使ったプレイヤー → 相手の順に 1 回ずつ。"""
        self.assertEqual(steps(song(False)), [("evolve_from_deck_none", 0), ("evolve_from_deck_none", 1)])
        self.assertEqual(steps(song(True)), [("evolve", 0), ("evolve", 1)])
        self.assertEqual(steps(song(True, True)), [("evolve", 0), ("each_player_declined", 1)])

    def test_audit_accepts_each_player_once(self):
        for args in ((False,), (True,), (True, True)):
            with self.subTest(args=args):
                done = song(*args)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        def twice(log, at):
            log.insert(at[0], dict(log[at[0]]))

        def same_player(log, at):
            log[at[1]]["player"] = 0

        def reversed_order(log, at):
            log[at[0]]["player"], log[at[1]]["player"] = 1, 0

        for change in (twice, same_player, reversed_order, lambda log, at: log.pop(at[0])):
            with self.subTest(change=change.__name__):
                self.assertTrue([p for p in log_problems(rewritten(song(False), change)) if NEEDLE in p])

    def test_document(self):
        doc = (ROOT / "docs" / "audit-evolution-song-v0.311.md").read_text(encoding="utf-8")
        for word in (WIGGLYTUFF, "しんかのうた", "11 件", "2,144 局", "evolve_from_deck_none"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-evolution-song-v0.311.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
