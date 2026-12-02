"""Level 1–10 campaign.

Quest text is built from the user's brief. Objectives use only the talk chain
(different starter and ender, no kill row) or a kill count against a bound
creature. Item objectives are not emitted, because no item id is invented.
"""

from __future__ import annotations

from .constants import CAPITALS, xp_to_reach_level
from .wzsp import Project, QuestRec


def generate(project: Project) -> Project:
    if not any(not n.deleted for n in project.npcs):
        raise ValueError("Generate the population before the campaign. Quests need the people who give them.")
    brief = project.race.brief.strip() or "the settlement and the land around it"
    race = project.race.name or "your people"
    city = CAPITALS.get(project.race.destination_city, {}).get("name") or project.race.destination_city or "a capital city"
    by_role: dict[str, list] = {}
    for npc in project.npcs:
        if not npc.deleted:
            by_role.setdefault(npc.role, []).append(npc)

    def giver(role: str, nth: int = 0):
        rows = by_role.get(role) or by_role.get("quest-giver") or by_role.get("leader") or []
        if not rows:
            raise ValueError("The population has no quest giver or leader.")
        return rows[nth % len(rows)]

    leader = giver("leader")
    guide = giver("quest-giver", 0)
    guide2 = giver("quest-giver", 1)
    priest = giver("priest") if by_role.get("priest") else guide
    scout = giver("scout") if by_role.get("scout") else giver("guard")
    hunter = giver("hunter") if by_role.get("hunter") else guide
    inn = giver("innkeeper") if by_role.get("innkeeper") else guide
    smith = giver("blacksmith") if by_role.get("blacksmith") else guide

    wildlife = next((t for t in project.territories if t.category == "neutral-wildlife"), None)
    border = next((t for t in project.territories if t.category == "hostile-faction"), None)
    strong = next((t for t in project.territories if t.category == "stronghold"), None)

    specs = []

    def add(**kwargs):
        specs.append(kwargs)

    add(chapter="Arrival", level=1, min_level=1, kind="story",
        title=f"Among {race}",
        starter=leader, ender=guide,
        objective=f"Speak with {guide.name}.",
        text=f"{leader.name} asks you to walk the landing and hear {guide.name} out. {brief}",
        completion=f"{guide.name} is waiting in the same settlement.",
        rationale="A delivery between two named people. No kill objective, so a new character is not thrown into combat.")
    add(chapter="Arrival", level=2, min_level=1, kind="story",
        title="Names of the holding",
        starter=guide, ender=inn,
        objective=f"Speak with {inn.name}.",
        text=f"{guide.name} sends you to {inn.name}, who keeps the landing's news. The point is to learn who lives here before anything is hunted.",
        completion=f"{inn.name} has the next task.",
        rationale="Second talk link. Introduces the inn as a hub.")
    if wildlife and wildlife.creature_entry:
        add(chapter="Arrival", level=2, min_level=1, kind="combat",
            title=f"{wildlife.creature_name} at the edge",
            starter=inn, ender=inn,
            objective=f"Defeat 6 {wildlife.creature_name}.",
            text=f"The near wilds are where {wildlife.creature_name} move. {inn.name} wants six of them driven off the path between the landing and the holding. They were chosen because the name matches your notes.",
            completion="Return to the landing.",
            creature=wildlife, count=6,
            rationale="First combat is the neutral-wildlife territory, after two talk quests, and the count is below a full clear.")
    else:
        add(chapter="Arrival", level=2, min_level=1, kind="story",
            title="Walk the near wilds",
            starter=inn, ender=guide2,
            objective=f"Tell {guide2.name} the path is still quiet.",
            text="No creature in the catalog matched the wildlife belt, so this step stays a message between two people instead of a kill.",
            completion=f"{guide2.name} takes the news.",
            rationale="Kill objective omitted because the wildlife territory has no bound creature.")
    add(chapter="Exploration", level=3, min_level=2, kind="story",
        title="The holding's work",
        starter=guide2, ender=smith,
        objective=f"Speak with {smith.name}.",
        text=f"{guide2.name} sends you into the holding. {smith.name} can say what the people are short of. {brief}",
        completion=f"Find {smith.name} in the holding.",
        rationale="Moves the player along the approved road into the main settlement.")
    add(chapter="Exploration", level=4, min_level=3, kind="escort",
        title="What the height sees",
        starter=smith, ender=scout,
        objective=f"Bring {smith.name} to {scout.name} at the watch.",
        text=f"{smith.name} will walk with you to the watch. {scout.name} is the person who can say whether the movement past the height is real. Turn the quest in with {scout.name}; the follow does not complete the quest by itself.",
        completion=f"{scout.name} is at the watch, not in the camp below.",
        rationale="Escort from the holding to the watch. Completion is a turn-in, because no verified complete-quest SmartAI action is used.")
    if border and border.creature_entry:
        add(chapter="Conflict", level=5, min_level=4, kind="combat",
            title=f"The {border.name}",
            starter=scout, ender=scout,
            objective=f"Defeat 8 {border.creature_name}.",
            text=f"{scout.name} names {border.creature_name} on the disputed ground. Eight is enough to learn the camp without asking the player to empty it.",
            completion="Return to the watch.",
            creature=border, count=8,
            rationale="First hostile faction, on the approved border territory.")
        add(chapter="Conflict", level=6, min_level=5, kind="combat",
            title=f"Inside {border.name}",
            starter=leader, ender=leader,
            objective=f"Defeat the leader's guard: 4 {border.creature_name}.",
            text=f"{leader.name} wants the camp on {border.name} thinned, not erased. Four of the same bound creature, closer to the camp.",
            completion=f"Report to {leader.name}.",
            creature=border, count=4,
            rationale="Camp pressure without a second invented enemy.")
    else:
        add(chapter="Conflict", level=5, min_level=4, kind="story",
            title="The border has no name yet",
            starter=scout, ender=leader,
            objective=f"Tell {leader.name} the border is unbound.",
            text="The disputed ground has no catalog creature whose name matches your notes. The quest records that gap instead of picking an unrelated creature.",
            completion=f"{leader.name} needs a creature chosen in the ecology studio.",
            rationale="Refuses to invent an enemy entry.")
    add(chapter="Escalation", level=7, min_level=6, kind="story",
        title="A reason to go further",
        starter=leader, ender=priest,
        objective=f"Speak with {priest.name}.",
        text=f"The holding can see the far ground. {leader.name} asks {priest.name} what the people stand to lose if that ground is ignored. {brief}",
        completion=f"{priest.name} has the last warning.",
        rationale="Keeps the middle of the campaign about the settlement, not another kill.")
    if strong and strong.creature_entry:
        add(chapter="Escalation", level=8, min_level=7, kind="combat",
            title=f"Approach to {strong.name}",
            starter=priest, ender=hunter,
            objective=f"Defeat 8 {strong.creature_name}.",
            text=f"The far stronghold is held by {strong.creature_name}. {priest.name} asks you to cut a path, then tell {hunter.name} whether it can be walked.",
            completion=f"{hunter.name} is the turn-in, so the player comes back out.",
            creature=strong, count=8,
            rationale="Uses the stronghold's bound creature and a return trip.")
        add(chapter="Resolution", level=9, min_level=8, kind="combat",
            title=f"The center of {strong.name}",
            starter=hunter, ender=leader,
            objective=f"Defeat 5 {strong.creature_name} at the camp.",
            text=f"{hunter.name} sends you to the camp leader's ground. Five of {strong.creature_name}, then home to {leader.name}.",
            completion=f"{leader.name} ends the fight's chapter.",
            creature=strong, count=5,
            rationale="Final confrontation stays on the approved stronghold, then returns to the holding.")
    else:
        add(chapter="Resolution", level=8, min_level=7, kind="story",
            title="The far ground is unnamed",
            starter=priest, ender=leader,
            objective=f"Tell {leader.name} that the stronghold has no bound creature.",
            text="The finale cannot name an enemy until the ecology pass binds one whose name matches your notes.",
            completion=f"{leader.name} is still the person the chapter returns to.",
            rationale="No invented finale creature.")
    add(chapter="Departure", level=10, min_level=10, kind="transition",
        title=f"The road to {city}",
        starter=leader, ender=leader,
        objective=f"Accept the way to {city}.",
        text=(
            f"{leader.name} is done with what the landing can teach. The next work is in {city}, "
            "which is an existing city, not a new capital. "
            "When you turn this in, a scripted teleport uses the coordinates stored from AzerothCore's game_tele table."
        ),
        completion=f"The turn-in teleports you to {city}. A follow-up is offered there by the same quest chain's final step.",
        rationale="Level 10 transition. Destination comes from the race's chosen capital, coordinates from game_tele.")

    quests: list[QuestRec] = []
    previous = ""
    for index, spec in enumerate(specs):
        quest_id = f"q-{index + 1:02d}"
        creature = spec.get("creature")
        quests.append(QuestRec(
            id=quest_id,
            title=spec["title"],
            chapter=spec["chapter"],
            level=spec["level"],
            min_level=spec["min_level"],
            kind=spec["kind"],
            text=spec["text"],
            objective=spec["objective"],
            completion=spec["completion"],
            starter_npc=spec["starter"].id,
            ender_npc=spec["ender"].id,
            prev_quest=previous,
            required_creature_entry=creature.creature_entry if creature else None,
            required_creature_name=creature.creature_name if creature else "",
            required_count=spec.get("count", 0),
            xp_difficulty=1 if spec["level"] <= 3 else 2 if spec["level"] <= 6 else 4,
            money_copper=25 * spec["level"],
            rationale=spec["rationale"],
            sort_index=index,
        ))
        if previous:
            # The previous quest's next pointer is the chain, not a branch.
            quests[-2].next_quest = quest_id
        previous = quest_id

    project.quests = [q for q in project.quests if q.locked and not q.deleted] + quests
    chain = [q for q in project.quests if not q.deleted]
    project.reports["quests"] = {
        "agent": "Quest Designer",
        "count": len(chain),
        "xp_to_level_10": xp_to_reach_level(10),
        "xp_note": (
            "player_xp_for_level sums to "
            f"{xp_to_reach_level(10)} from level 1 through 9. "
            "Quest XP itself comes from QuestXP.dbc via RewardXPDifficulty, which is not in this repository, "
            "so the progression gate does not pretend to know the exact quest XP."
        ),
        "chapters": sorted({q.chapter for q in chain}),
    }
    return project
