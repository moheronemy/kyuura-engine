"""監査のテストのための、正式な対戦開始（``new_game``）からの局を作る道具（v0.315）。組み立てた盤面（``build_test_state``）にはログがないので、``log_audit.log_problems`` には、
はじめから進めた局が要る。集合は、指定しなければ CS-KYUURA-PLAY-TR45@1。規則は確かめない（使う側のテストが確かめる）。"""

from __future__ import annotations

from collections import Counter
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, PlayTrainer, ResolveDecision, apply_command, new_game
from tests import helpers as H

TR45 = "CS-KYUURA-PLAY-TR45@1"


def deck(cards: dict[str, int]) -> list[str]:
    """``cards``（カード → 枚数）の残りを「水」の基本エネルギーカードにした 60 枚。"""
    listed = [card for card, count in cards.items() for _ in range(count)]
    return listed + [H.WATER] * (60 - len(listed))


class Game:
    """プレイヤー 0 が先の局。``hands`` は、プレイヤーごとの最初の手札に入っていてほしいカード。"""

    def __init__(self, decks, hands, conventions=TR45):
        def opening(state):
            held = [Counter(state.cards[u].card_id for u in p.hand) for p in state.players]
            return state.mulligan_rounds == () and all(not Counter(want) - have for want, have in zip(hands, held))

        self.state = new_game(*decks, H.find_seed(*decks, opening, limit=200000), conventions=conventions)

    def do(self, command):
        self.state = apply_command(self.state, command)
        return self

    def uid(self, player: int, card: str) -> int:
        return H.uids(self.state, player, "hand", card)[0]

    def active(self, player: int):
        return self.state.players[player].active

    def place(self, player: int, active: str, bench=()):
        used = [self.uid(player, active)]
        for card in bench:
            used.append(next(u for u in H.uids(self.state, player, "hand", card) if u not in used))
        return self.do(PlaceStartingPokemon(player, used[0], tuple(used[1:])))

    def start(self):
        self.state = H.finish_setup(self.state, janken_winner=0)
        return self

    def attach(self, player: int, card: str = H.WATER):
        return self.do(AttachEnergy(player, self.uid(player, card), self.active(player).card))

    def evolve(self, player: int, card: str):
        return self.do(EvolvePokemon(player, self.uid(player, card), self.active(player).pokemon_id))

    def trainer(self, player: int, card: str):
        return self.do(PlayTrainer(player, self.uid(player, card)))

    def end(self, turns: int = 1):
        for _ in range(turns):
            self.do(EndTurn(self.state.current_player))
        return self

    def answer(self, choices=None):
        """待っている決定に答える（``choices`` がなければ、選べるもののはじめから必要な数。0 個でもよい決定なら 1 個）。"""
        d = self.state.decision
        return self.do(ResolveDecision(d.player, d.id, tuple(d.options[:max(1, d.min_choices)]) if choices is None else tuple(choices)))

    def answer_all(self):
        while self.state.decision is not None:
            self.answer()
        return self


def rewritten(state, change):
    """ログの写しを ``change``（ログの list を受け取る）で書きかえた状態。"""
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log)
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


def position(log, **fields) -> int:
    """項目が ``fields`` と同じ最後のログの位置。"""
    return max(i for i, e in enumerate(log) if all(e.get(k) == v for k, v in fields.items()))
