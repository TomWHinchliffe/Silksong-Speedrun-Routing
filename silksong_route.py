"""
Hollow Knight: Silksong - Any% Bell Route Speedrun Graph Model
==============================================================
Models the speedrun as a directed weighted graph where:
  - Nodes  = major split checkpoints (game states)
  - Edges  = transitions between splits, weighted by segment time (seconds)

Each node carries:
  - split_name        : human-readable split label
  - autosplit_name    : LiveSplit/AutoSplitter event name
  - segment_time_s    : ComSoB segment time in seconds (edge weight to this node)
  - cumulative_time_s : ComSoB total time in seconds (sanity-check / heuristic baseline)
  - prerequisites     : GameStatePrerequisites – what must be true to reach this state

Prerequisites track four categories:
  - abilities   : movement/combat abilities unlocked  (e.g. "Swift Step")
  - silk_skills : silk-based attack skills            (e.g. "Silk Spear")
  - bosses      : bosses that must have been defeated (e.g. "Lace 1")
  - rosaries    : minimum rosary count required       (int)

HOW TO EXTEND
-------------
1. Add a new SplitNode to SPLITS below, following the same pattern.
2. Add a directed edge in EDGES as (from_id, to_id).  Multiple edges per node
   are supported for future branching routes.
3. Tighten prerequisite lists once you have verified the real routing logic –
   the helper `set_prerequisites()` lets you update any node after construction.

USAGE
-----
    python silksong_route.py

Prints the graph topology, a route summary, and a prerequisite audit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class GameStatePrerequisites:
    """What the player must have obtained/done before reaching a split."""
    abilities:   list[str] = field(default_factory=list)
    silk_skills: list[str] = field(default_factory=list)
    bosses:      list[str] = field(default_factory=list)
    rosaries:    int = 0

    def is_satisfied_by(self, state: "RunState") -> bool:
        """Return True if a RunState meets all prerequisites."""
        for ability in self.abilities:
            if ability not in state.abilities:
                return False
        for skill in self.silk_skills:
            if skill not in state.silk_skills:
                return False
        for boss in self.bosses:
            if boss not in state.bosses_defeated:
                return False
        if state.rosaries < self.rosaries:
            return False
        return True

    def __str__(self) -> str:
        parts = []
        if self.abilities:
            parts.append(f"abilities={self.abilities}")
        if self.silk_skills:
            parts.append(f"silk_skills={self.silk_skills}")
        if self.bosses:
            parts.append(f"bosses={self.bosses}")
        if self.rosaries:
            parts.append(f"rosaries≥{self.rosaries}")
        return ", ".join(parts) if parts else "none"


@dataclass
class RunState:
    """
    Tracks the accumulated player state during a simulated run.
    Used to evaluate whether prerequisites are met at each node.
    """
    abilities:       set[str] = field(default_factory=set)
    silk_skills:     set[str] = field(default_factory=set)
    bosses_defeated: set[str] = field(default_factory=set)
    rosaries:        int = 0


@dataclass
class SplitNode:
    """
    A single checkpoint in the speedrun graph.

    Parameters
    ----------
    node_id : str
        Unique snake_case identifier used for edge lookups.
    split_name : str
        Human-readable label shown in LiveSplit.
    autosplit_name : str
        The AutoSplitter event string.
    segment_time_s : float
        ComSoB segment time in seconds (this is the edge weight *into* this node).
    cumulative_time_s : float
        ComSoB running total in seconds (useful as an A* heuristic baseline).
    prerequisites : GameStatePrerequisites
        What the player must have obtained/done to *reach* this state.
    grants : GameStatePrerequisites | None
        What the player gains *at* this split (abilities, bosses, etc.).
        Set to None if the split is a pure traversal checkpoint.
    notes : str
        Free-text notes for route planning.
    """
    node_id:           str
    split_name:        str
    autosplit_name:    str
    segment_time_s:    float
    cumulative_time_s: float
    prerequisites:     GameStatePrerequisites = field(default_factory=GameStatePrerequisites)
    grants:            Optional[GameStatePrerequisites] = None
    notes:             str = ""

    def set_prerequisites(self, **kwargs) -> None:
        """
        Convenience updater. Keyword arguments mirror GameStatePrerequisites fields.
        Example:
            node.set_prerequisites(abilities=["Swift Step"], bosses=["Lace 1"])
        """
        if "abilities" in kwargs:
            self.prerequisites.abilities = kwargs["abilities"]
        if "silk_skills" in kwargs:
            self.prerequisites.silk_skills = kwargs["silk_skills"]
        if "bosses" in kwargs:
            self.prerequisites.bosses = kwargs["bosses"]
        if "rosaries" in kwargs:
            self.prerequisites.rosaries = kwargs["rosaries"]

    def time_str(self, seconds: float) -> str:
        m, s = divmod(seconds, 60)
        return f"{int(m):02d}:{s:05.2f}"

    def __str__(self) -> str:
        return (
            f"[{self.node_id}] {self.split_name!r}\n"
            f"  segment : {self.time_str(self.segment_time_s)}"
            f"  |  cumulative : {self.time_str(self.cumulative_time_s)}\n"
            f"  prereqs : {self.prerequisites}\n"
            f"  grants  : {self.grants or 'nothing tracked'}"
            + (f"\n  notes   : {self.notes}" if self.notes else "")
        )


# ---------------------------------------------------------------------------
# Helper: parse "M:SS.ss" or "MM:SS.ss" into total seconds
# ---------------------------------------------------------------------------

def parse_time(t: str) -> float:
    """Convert 'M:SS.ss' or 'MM:SS.ss' string to float seconds."""
    t = t.strip()
    match = re.fullmatch(r"(\d+):(\d{2}\.\d+)", t)
    if not match:
        raise ValueError(f"Cannot parse time string: {t!r}")
    minutes, secs = match.groups()
    return int(minutes) * 60 + float(secs)


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

class SpeedrunGraph:
    """
    Directed weighted graph of speedrun splits.

    Nodes are SplitNode instances keyed by node_id.
    Edges are directed: (from_id, to_id) with the weight stored on the
    *destination* node as segment_time_s (time spent to reach that node).

    For future work, edges can be extended to carry their own metadata
    (e.g. stochastic weights, glitch tags, difficulty ratings).
    """

    def __init__(self) -> None:
        self.nodes: dict[str, SplitNode] = {}
        self.edges: dict[str, list[str]] = {}  # adjacency list: from_id -> [to_id, ...]

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def add_node(self, node: SplitNode) -> None:
        if node.node_id in self.nodes:
            raise ValueError(f"Duplicate node_id: {node.node_id!r}")
        self.nodes[node.node_id] = node
        self.edges.setdefault(node.node_id, [])

    def add_edge(self, from_id: str, to_id: str) -> None:
        for nid in (from_id, to_id):
            if nid not in self.nodes:
                raise KeyError(f"Unknown node_id {nid!r} – add the node first.")
        self.edges.setdefault(from_id, []).append(to_id)

    def set_prerequisites(self, node_id: str, **kwargs) -> None:
        """Delegate to the node's own updater for clean external calls."""
        self.nodes[node_id].set_prerequisites(**kwargs)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> SplitNode:
        return self.nodes[node_id]

    def successors(self, node_id: str) -> list[SplitNode]:
        return [self.nodes[nid] for nid in self.edges.get(node_id, [])]

    def total_cosob_time(self) -> float:
        """Sum of all segment times – the theoretical ComSoB total."""
        return sum(n.segment_time_s for n in self.nodes.values())

    # ------------------------------------------------------------------
    # Greedy simulation (prerequisite-aware)
    # ------------------------------------------------------------------

    def simulate_run(self, start_id: str) -> tuple[list[SplitNode], float]:
        """
        Walk the graph from start_id, following edges greedily (first valid
        successor) and updating RunState as we go.  Returns the ordered list
        of visited nodes and total time.

        This is a placeholder for the full search algorithm – replace with
        Dijkstra / A* / bitmask DP once the state space is better defined.
        """
        state = RunState()
        visited: list[SplitNode] = []
        current_id = start_id
        total_time = 0.0

        while True:
            node = self.nodes[current_id]
            visited.append(node)
            total_time += node.segment_time_s

            # Apply grants from this node to accumulated state
            if node.grants:
                state.abilities.update(node.grants.abilities)
                state.silk_skills.update(node.grants.silk_skills)
                state.bosses_defeated.update(node.grants.bosses)
                state.rosaries += node.grants.rosaries

            next_ids = self.edges.get(current_id, [])
            if not next_ids:
                break

            # Pick first successor whose prerequisites are met
            chosen = None
            for nid in next_ids:
                candidate = self.nodes[nid]
                if candidate.prerequisites.is_satisfied_by(state):
                    chosen = nid
                    break

            if chosen is None:
                print(f"  ⚠  No valid successor from {current_id!r} given current state.")
                break
            current_id = chosen

        return visited, total_time

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def print_graph(self) -> None:
        print("=" * 70)
        print("SILKSONG ANY% BELL ROUTE – SPEEDRUN GRAPH")
        print("=" * 70)
        for node_id, node in self.nodes.items():
            print(node)
            succs = self.edges.get(node_id, [])
            if succs:
                print(f"  → next : {succs}")
            print()

    def print_route_summary(self, route: list[SplitNode], total: float) -> None:
        col_w = [28, 10, 12]
        header = (
            f"{'Split':<{col_w[0]}} {'Segment':>{col_w[1]}} {'Cumulative':>{col_w[2]}}"
        )
        print("=" * 70)
        print("ROUTE SUMMARY (greedy simulation)")
        print("=" * 70)
        print(header)
        print("-" * sum(col_w))
        running = 0.0
        for node in route:
            running += node.segment_time_s
            seg  = node.time_str(node.segment_time_s)
            cum  = node.time_str(running)
            print(f"{node.split_name:<{col_w[0]}} {seg:>{col_w[1]}} {cum:>{col_w[2]}}")
        print("-" * sum(col_w))
        cosob = node.time_str(self.total_cosob_time())
        print(f"{'Total (simulated)':<{col_w[0]}} {'':>{col_w[1]}} {node.time_str(total):>{col_w[2]}}")
        print(f"{'ComSoB theoretical':<{col_w[0]}} {'':>{col_w[1]}} {cosob:>{col_w[2]}}")
        print()

    def print_prerequisite_audit(self) -> None:
        print("=" * 70)
        print("PREREQUISITE AUDIT")
        print("(All prerequisites currently set to previous node – update manually)")
        print("=" * 70)
        for node_id, node in self.nodes.items():
            prereq_str = str(node.prerequisites)
            flag = "✓" if prereq_str == "none" else "·"
            print(f"  {flag} {node.split_name:<30}  prereqs: {prereq_str}")
        print()


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_silksong_bell_route() -> SpeedrunGraph:
    """
    Constructs the Any% Bell Route graph from ComSoB data.

    Segment times are the edge weights (time spent to traverse into a node).
    Grants and prerequisites are loaded from prerequisites.py – edit that
    file to update routing constraints without touching this logic.

    To add a new split:
      1. Append a row to `raw` below.
      2. The linear edge loop will wire it automatically.
         For branching routes, call graph.add_edge() explicitly afterwards.
      3. Add its grants/prerequisites entries to prerequisites.py.
    """

    # Deferred import avoids a circular dependency: prerequisites.py imports
    # GameStatePrerequisites from this module, so we wait until all classes
    # are defined before pulling the data back in.
    from prerequisites import GRANTS_MAP, PREREQUISITES_MAP

    # ------------------------------------------------------------------
    # Raw split data  (split_name, autosplit_name, segment_mm_ss, total_mm_ss)
    # ------------------------------------------------------------------
    raw: list[tuple[str, str, str, str]] = [
        ("Moss Mother",              "Moss Mother (Transition)",               "2:25.32", "02:25.32"),
        ("Silk Spear",               "Silk Spear (Transition)",                "2:50.17", "05:15.49"),
        ("Marrow Bell",              "Marrow Bell (Event)",                    "2:13.61", "07:29.10"),
        ("Swift Step",               "Swift Step (Transition)",                "2:51.08", "10:20.18"),
        ("Lace 1",                   "Lace 1 (Transition)",                    "0:50.18", "11:10.36"),
        ("Drifter's Cloak",          "Drifter's Cloak (Transition)",           "1:57.12", "13:07.48"),
        ("Greymoor Bell",            "Greymoor Bell (Event)",                  "1:41.94", "14:49.42"),
        ("Moorwing",                 "Moorwing (Transition)",                  "1:38.09", "16:27.51"),
        ("Cling Grip",               "Cling Grip (Transition)",                "2:39.61", "19:07.12"),
        ("Bellhart Bell",            "Bellhart Bell (Event)",                  "3:25.62", "22:32.74"),
        ("Shellwood Bell",           "Shellwood Bell (Event)",                 "1:31.61", "24:04.35"),
        ("Act 2 Start",              "Act 2 Started (Event)",                  "2:52.43", "26:56.78"),
        ("Cogwork Dancers",          "Main Menu (Menu)",                       "3:38.67", "30:35.45"),
        ("Whispering Vaults Arena",  "Enter Whispering Vaults (Transition)",   "1:41.27", "32:16.72"),
        ("Trobbio",                  "Trobbio (Transition)",                   "1:37.46", "33:54.18"),
        ("Clawline",                 "Post-Clawline Arena (Transition)",       "1:54.18", "35:48.36"),
        ("Vaultkeeper's Melody",     "Vaultkeepers Melody (Transition)",       "1:45.94", "37:34.30"),
        ("Architect's Melody",       "Architects Melody (Transition)",         "2:06.65", "39:40.95"),
        ("Enter High Halls Arena",   "Enter High Halls Gauntlet (Transition)", "1:18.54", "40:59.49"),
        ("Conductor's Melody",       "Conductors Melody (Transition)",         "2:33.48", "43:32.97"),
        ("Enter Lace 2",             "Enter Lace 2 (Transition)",              "1:34.44", "45:07.41"),
        ("Lace 2",                   "Post-Lace 2 Arena (Transition)",         "1:52.29", "46:59.70"),
        ("Grand Mother Silk",        "Credits Roll (Ending)",                  "2:23.12", "49:22.82"),
    ]

    # ------------------------------------------------------------------
    # Build node_ids from split names and construct nodes
    # Node IDs are snake_case; non-alphanumeric characters become '_'.
    # e.g. "Drifter's Cloak" -> "drifter_s_cloak"
    # ------------------------------------------------------------------
    def to_node_id(name: str) -> str:
        return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

    splits: list[SplitNode] = []
    for split_name, autosplit_name, seg_str, cum_str in raw:
        nid = to_node_id(split_name)
        node = SplitNode(
            node_id=nid,
            split_name=split_name,
            autosplit_name=autosplit_name,
            segment_time_s=parse_time(seg_str),
            cumulative_time_s=parse_time(cum_str),
            grants=GRANTS_MAP.get(nid),
            prerequisites=PREREQUISITES_MAP.get(nid, GameStatePrerequisites()),
        )
        splits.append(node)

    # ------------------------------------------------------------------
    # Assemble graph with a linear edge chain for the current route order.
    # To model alternative orderings or branches, call graph.add_edge()
    # explicitly after this block.
    # ------------------------------------------------------------------
    graph = SpeedrunGraph()

    for node in splits:
        graph.add_node(node)

    for i in range(len(splits) - 1):
        graph.add_edge(splits[i].node_id, splits[i + 1].node_id)

    return graph


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    graph = build_silksong_bell_route()

    graph.print_graph()

    route, total = graph.simulate_run("moss_mother")
    graph.print_route_summary(route, total)

    graph.print_prerequisite_audit()

    # Quick sanity check
    cosob = graph.total_cosob_time()
    m, s = divmod(cosob, 60)
    print(f"ComSoB theoretical total: {int(m):02d}:{s:05.2f}  ({cosob:.2f}s)")
