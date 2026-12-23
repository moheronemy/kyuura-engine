"""続行規約の登録・厳密側・保存・対戦の入口の、どの版でも同じ確かめ（v0.323）。版ごとのテストが ``ConventionChecks`` を継いで、規約・集合・止まる盤面を渡す。"""

from __future__ import annotations

import json
import pathlib
import re

from kyuura_engine import UnsupportedError, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr45_v0_295 as T45
from tests.helpers import apply_kernel

ROOT = pathlib.Path(__file__).resolve().parent.parent
under, snap = T11.under, T11.snap


def tr(number: int) -> tuple[str, int]:
    return (f"CS-KYUURA-PLAY-TR{number}", 1)


def records(state, convention: str):
    return [dict(e) for e in state.log if e["kind"] == "convention_applied" and e["convention"] == convention]


class ConventionChecks:
    """継ぐ側が決めるもの: ``TR``（集合の番号）・``VERSION``・``CONV``・``SCENES``・``REPLACES``（入れかえた規約か None）・``PATHS``（なければ ()）・``DOC``・
    ``stops()``（(名前, 状態を作る関数(集合), コマンド, 停止コード) の並び）。"""

    TR: int
    VERSION: str
    CONV: str
    SCENES: tuple
    REPLACES = None  # 入れかえた規約（2 つ以上なら並び）
    PATHS: tuple = ()
    DOC: str
    SHEET = "play-stop-decision-sheet-v0.322.md"  # 決定用の一覧（v0.351 からの版は v0.349 の一覧）
    CARDS: tuple = ()

    def stops(self):
        raise NotImplementedError

    def test_registration(self):
        spec, before = C.SETS[tr(self.TR)], C.SETS[tr(self.TR - 1)]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        replaced = () if self.REPLACES is None else (self.REPLACES,) if isinstance(self.REPLACES, str) else self.REPLACES  # v0.420: 2 つ以上なら並び
        kept = tuple(m for m in before.members if m[0] not in replaced)
        self.assertEqual(len(kept), len(before.members) - len(replaced))
        self.assertEqual(spec.members, kept + ((self.CONV, 1),))
        self.assertEqual(C.validate(spec), [])
        self.assertEqual(C.identity_of(spec).digest, C.PINNED_SET_DIGESTS[tr(self.TR)])
        convention = C.CONVENTIONS[(self.CONV, 1)]
        self.assertEqual(C.convention_digest(convention), C.PINNED_CONVENTION_DIGESTS[(self.CONV, 1)])
        self.assertEqual((convention.layer, convention.approval, convention.scenes), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED, self.SCENES))
        self.assertEqual(tuple(convention.content.get("paths", ())), self.PATHS)
        self.assertIn((self.CONV, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual(convention.conflicts, tuple((r, 1) for r in replaced))

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in T45.EXISTING_SET_DIGESTS.items():
            self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
        for key in C.SETS:
            number = re.fullmatch(r"CS-KYUURA-PLAY-TR(\d+)", key[0])
            if number is None or int(number.group(1)) < self.TR:
                self.assertNotIn((self.CONV, 1), C.SETS[key].members, key)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_engine_does_not_branch_on_the_convention_or_card(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{self.CONV}"', path.read_text(encoding="utf-8"), path.name)
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            for card in self.CARDS:
                self.assertNotRegex(path.read_text(encoding="utf-8"), rf"[\"']{re.escape(card)}[\"']", path.name)

    def test_strict_and_previous_sets_still_stop(self):
        """既定の集合と 1 つ前の集合では、今までどおり止まる（状態・乱数・ログは変わらない）。新しい集合では止まらない。"""
        for label, build, command, code in self.stops():
            for key in (C.DEFAULT_SET, tr(self.TR - 1)):
                for mode in (None, *PREFLIGHT_MODES):
                    with self.subTest(label=label, key=key[0], mode=mode):
                        state = build(key)
                        before = snap(state)
                        with self.assertRaises(UnsupportedError) as caught:
                            apply_command(state, command) if mode is None else apply_kernel(state, command, preflight=mode)
                        self.assertEqual(caught.exception.code, code)
                        self.assertEqual(snap(state), before)
            results = [apply_kernel(build(tr(self.TR)), command, preflight=mode) for mode in PREFLIGHT_MODES]
            self.assertEqual(len({repr(snap(state)) for state in results}), 1, label)  # どの先読みの方法でも同じ

    def test_hosted_game_accepts_only_in_the_new_set(self):
        for label, build, command, code in self.stops():
            with self.subTest(label=label):
                player = command.player
                old = A.HostedGame(build(tr(self.TR - 1))).submit(command, submitter=player)
                self.assertEqual((old.outcome, old.diagnosis.diagnostic_id), (D.REJECTED, code))
                self.assertEqual(A.HostedGame(build(tr(self.TR))).submit(command, submitter=player).outcome, D.ACCEPTED)

    def audited(self, state):
        """状態・観測・規約の記録の確かめ、保存と復元（記録と集合が残る）、記録が全員に同じに見えること。"""
        T11.audited(self, state)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.conventions), ("restored", state.conventions))
        self.assertEqual(records(report.state, self.CONV), records(state, self.CONV))
        seen = [[dict(e) for e in visible_log(state, viewer) if e.get("convention") == self.CONV] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])

    def test_document(self):
        doc = (ROOT / "docs" / f"{self.DOC}.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / f"{self.DOC}.json").read_text(encoding="utf-8"))
        key = tr(self.TR)
        for word in (self.CONV, key[0], C.PINNED_CONVENTION_DIGESTS[(self.CONV, 1)], C.PINNED_SET_DIGESTS[key], *self.SCENES):
            self.assertIn(word, doc)
        self.assertEqual((data["engine_version"], data["convention"]["id"], data["convention"]["digest"]), (self.VERSION, self.CONV, C.PINNED_CONVENTION_DIGESTS[(self.CONV, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["digest"], data["set"]["members"]), (key[0], C.PINNED_SET_DIGESTS[key], len(C.SETS[key].members)))
        self.assertEqual(tuple(data["convention"]["paths"]), self.PATHS)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", f"docs/{self.SHEET}"):
            self.assertIn(f"{self.DOC}.md", (ROOT / path).read_text(encoding="utf-8"), path)
