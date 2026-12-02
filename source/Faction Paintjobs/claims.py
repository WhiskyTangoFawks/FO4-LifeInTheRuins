"""Each paintjob's tier or factions, and each leveled list's faction."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from table import Table
from world import LVLN, Config, Faction, Paintjob, World

DEFAULT_TIER = 'Default'


@dataclass(frozen=True)
class Claim:
    """The paintjobs a faction or the epic tier claims, its leveled lists that can spawn an item with one of them, and the items its
    paintjobs reach: those its lists spawn, or for the epic tier each item, as the game gives legendary gear the epic keyword.

    borrowed holds the other factions' lists its NPCs' gear comes through to that can spawn an item with one of its paintjobs. Its
    paintjobs reach their items too. rewired holds the NPCs, leveled NPCs and outfits on the way that come to name a wrapper of a
    borrowed list or a copy, and shared those of them that the faction gets a copy of."""
    faction: Faction
    paintjobs: frozenset[str]
    lists: frozenset[str]
    items: frozenset[str]
    borrowed: frozenset[str] = frozenset()
    rewired: frozenset[str] = frozenset()
    shared: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Claims:
    """The default tier's paintjobs, and the claims of the tiers whose paintjobs go into templates tagged with a keyword: the epic tier,
    then each faction."""
    default: frozenset[str]
    tagged: tuple[Claim, ...]

    def craft_only(self, chosen: Table) -> frozenset[str]:
        """The paintjobs items get that reach no item in the world."""
        reached: set[str] = set()
        for item, given in chosen.items():
            reached |= given & self.default
            for each in self.tagged:
                if item in each.items:
                    reached |= given & each.paintjobs
        return frozenset().union(*chosen.values()) - reached


def claim(world: World, chosen: Table, config: Config) -> Claims:
    """A paintjob a faction claims is no default or epic paintjob. A faction or the epic tier never claims a "no paint". A leveled list
    is the epic tier's, else the first faction's, whose words its name holds. An NPC is the first faction's whose game factions it is in."""
    painting = {key: paintjob for key, paintjob in world.paintjobs.items() if not paintjob.is_no_paint}
    by_faction = {faction: _named(painting, faction.paintjob_words) for faction in config.factions}
    factions = frozenset().union(*by_faction.values())
    claimed = {config.epic: _named(painting, config.epic.paintjob_words) - factions} | by_faction
    no_paints = frozenset(world.paintjobs.keys() - painting.keys())
    default = no_paints | _named(painting, config.default_words) - factions
    owner = {
        key: next((faction for faction in claimed if holds(leveled_list.editor_id, faction.list_words)), None)
        for key, leveled_list in world.lists.items()}
    users = _users(world.gear, {
        npc: next((faction for faction in config.factions if faction.game_factions & game_factions), None)
        for npc, game_factions in world.npc_factions.items()})
    leveled_npcs = {key for key, record in world.records.items() if record.record_type == LVLN}
    tagged: list[Claim] = []
    for faction, paintjobs in claimed.items():
        spawning = {key for key, leveled_list in world.lists.items() if any(chosen.get(item, frozenset()) & paintjobs for item in leveled_list.items)}
        lists = frozenset(key for key in spawning if owner[key] is faction)
        borrowable = frozenset(key for key in spawning if owner[key] not in (None, faction, config.epic))
        reaching = _reaching(world.gear, borrowable, {key for key, its_users in users.items() if faction in its_users})
        borrowed = borrowable & frozenset().union(*(world.gear[key] for key in reaching))
        # A leveled NPC gets a copy whoever uses it, as an NPC may take its face from it, and a copied NPC has none.
        shared = frozenset(key for key in reaching if users[key] != {faction} or key in leveled_npcs)
        rewired = frozenset(key for key in reaching if key in shared or world.gear[key] & (borrowed | shared))
        items = frozenset(world.items) if faction is config.epic else frozenset().union(*(world.lists[key].items for key in lists | borrowed))
        tagged.append(Claim(faction, paintjobs, lists, items, borrowed, rewired, shared))
    return Claims(default, tuple(tagged))


def _users(gear: Mapping[str, frozenset[str]], faction_of: Mapping[str, Faction | None]) -> dict[str, set[Faction | None]]:
    """For each record an NPC's gear comes through, the factions of the NPCs that use it, None for an NPC of no faction."""
    users: dict[str, set[Faction | None]] = {}
    for npc, faction in faction_of.items():
        stack = [npc]
        while stack:
            key = stack.pop()
            if key in gear and faction not in users.setdefault(key, set()):
                users[key].add(faction)
                stack += gear[key]
    return users


def _reaching(gear: Mapping[str, frozenset[str]], lists: frozenset[str], among: set[str]) -> frozenset[str]:
    """Those among the records whose gear comes through to one of the lists."""
    leads: dict[str, bool] = {}

    def leads_to(key: str) -> bool:
        if key not in leads:
            leads[key] = False
            leads[key] = any(named in lists or (named in gear and leads_to(named)) for named in gear[key])
        return leads[key]

    return frozenset(key for key in among if leads_to(key))


def _named(paintjobs: Mapping[str, Paintjob], words: frozenset[str]) -> frozenset[str]:
    return frozenset(key for key, paintjob in paintjobs.items() if holds(paintjob.name, words))


def holds(name: str, words: Iterable[str]) -> bool:
    """Whether the name holds one of the words, ignoring case. A word in a name starts at its start, a capital or after a character
    that is no letter, and ends before one of these, so EditorIDs split into words as names do."""
    lowered = name.lower()
    for word in words:
        start = lowered.find(word.lower())
        while start >= 0:
            if _is_edge(name, start) and _is_edge(name, start + len(word)):
                return True
            start = lowered.find(word.lower(), start + 1)
    return False


def _is_edge(name: str, index: int) -> bool:
    return index in (0, len(name)) or not (name[index - 1].isalpha() and name[index].isalpha()) or name[index].isupper()
