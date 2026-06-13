"""
prerequisites.py – Silksong Any% Bell Route
============================================
All prerequisite and grant data for each split node, separated from the
graph logic so they can be updated independently.

HOW TO EDIT
-----------
Both dictionaries are keyed by node_id – the snake_case version of the
split name, where any non-alphanumeric character becomes an underscore.
A quick reference for names with punctuation:

    "Drifter's Cloak"    -> "drifter_s_cloak"
    "Vaultkeeper's Melody" -> "vaultkeeper_s_melody"
    "Architect's Melody"   -> "architect_s_melody"
    "Conductor's Melody"   -> "conductor_s_melody"

GRANTS_MAP
    What the player *gains* at a split: abilities, silk skills, bosses
    defeated, or rosaries collected.  Only list things that actually gate
    later sections of the route.  Nodes not present here grant nothing.

PREREQUISITES_MAP
    What the player must already have to *reach* a split.  Nodes not
    present here have no hard prerequisites (i.e. any run state is valid).

    Update these as you verify the real routing gates in-game.
    Nodes marked with TODO still need verification.
"""

from silksong_route import GameStatePrerequisites

# ---------------------------------------------------------------------------
# GRANTS_MAP
# What each split awards the player upon completion.
# ---------------------------------------------------------------------------

GRANTS_MAP: dict[str, GameStatePrerequisites] = {
    # --- Bosses ---
    "moss_mother":    GameStatePrerequisites(bosses=["Moss Mother"]),
    "lace_1":         GameStatePrerequisites(bosses=["Lace 1"]),
    "moorwing":       GameStatePrerequisites(bosses=["Moorwing"]),
    "cogwork_dancers": GameStatePrerequisites(bosses=["Cogwork Dancers"]),
    "trobbio":        GameStatePrerequisites(bosses=["Trobbio"]),
    "lace_2":         GameStatePrerequisites(bosses=["Lace 2"]),

    # --- Abilities ---
    "swift_step":     GameStatePrerequisites(abilities=["Swift Step"]),
    "drifter_s_cloak": GameStatePrerequisites(abilities=["Drifter's Cloak"]),
    "cling_grip":     GameStatePrerequisites(abilities=["Cling Grip"]),
    "clawline":       GameStatePrerequisites(abilities=["Clawline"]),

    # --- Silk Skills ---
    "silk_spear":     GameStatePrerequisites(silk_skills=["Silk Spear"]),

    # --- Rosaries ---
    # Add entries here once rosary counts are known, e.g.:
    # "some_split": GameStatePrerequisites(rosaries=500),
}


# ---------------------------------------------------------------------------
# PREREQUISITES_MAP
# What the player must already have to legally reach each split.
# ---------------------------------------------------------------------------

PREREQUISITES_MAP: dict[str, GameStatePrerequisites] = {
    # Silk Spear room is locked until Moss Mother is defeated.
    "silk_spear": GameStatePrerequisites(
        bosses=["Moss Mother"],
    ),

    # Greymoor Bell is in an area gated by Lace 1 and Drifter's Cloak.
    "greymoor_bell": GameStatePrerequisites(
        bosses=["Lace 1"],
        abilities=["Drifter's Cloak"],
    ),

    # Cling Grip area requires Moorwing cleared, plus both early mobility tools.
    "cling_grip": GameStatePrerequisites(
        bosses=["Moorwing"],
        abilities=["Drifter's Cloak", "Swift Step"],
    ),

    # Act 2 gate: all four bells rung and main Act 1 bosses defeated.
    # NOTE: Cogwork Dancers is fought *after* Act 2 begins – not listed here.
    # TODO: confirm the exact bell/boss requirements for the Act 2 gate.
    "act_2_start": GameStatePrerequisites(
        bosses=["Lace 1", "Moorwing"],
    ),

    # Lace 2 requires full mobility kit and Act 2 bosses cleared.
    # TODO: verify whether all three melodies are strictly required or just Clawline.
    "lace_2": GameStatePrerequisites(
        abilities=["Clawline", "Cling Grip", "Swift Step", "Drifter's Cloak"],
        bosses=["Cogwork Dancers", "Trobbio"],
    ),

    # --- Nodes with no hard prerequisites (yet) ---
    # These are listed explicitly so the intent is clear; they currently
    # require nothing beyond reaching the previous node in the route.
    # Fill them in as you verify routing gates in-game.
    #
    # "moss_mother":            GameStatePrerequisites(),  # start of run
    # "marrow_bell":            GameStatePrerequisites(),  # TODO
    # "swift_step":             GameStatePrerequisites(),  # TODO
    # "lace_1":                 GameStatePrerequisites(),  # TODO
    # "drifter_s_cloak":        GameStatePrerequisites(),  # TODO
    # "moorwing":               GameStatePrerequisites(),  # TODO
    # "bellhart_bell":          GameStatePrerequisites(),  # TODO
    # "shellwood_bell":         GameStatePrerequisites(),  # TODO
    # "cogwork_dancers":        GameStatePrerequisites(),  # TODO
    # "whispering_vaults_arena":GameStatePrerequisites(),  # TODO
    # "trobbio":                GameStatePrerequisites(),  # TODO
    # "clawline":               GameStatePrerequisites(),  # TODO
    # "vaultkeeper_s_melody":   GameStatePrerequisites(),  # TODO
    # "architect_s_melody":     GameStatePrerequisites(),  # TODO
    # "enter_high_halls_arena": GameStatePrerequisites(),  # TODO
    # "conductor_s_melody":     GameStatePrerequisites(),  # TODO
    # "enter_lace_2":           GameStatePrerequisites(),  # TODO
    # "grand_mother_silk":      GameStatePrerequisites(),  # TODO (end of run)
}
