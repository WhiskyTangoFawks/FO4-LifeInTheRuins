"""Each paintjob's tier or factions, and each leveled list's faction."""
from collections.abc import Callable, Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass

from table import Table
from world import LVLN, Config, Faction, Paintjob, World

DEFAULT_TIER = 'Default'


@dataclass(frozen=True)
class Claim:
    """The paintjobs a faction or the epic tier claims, its leveled lists that can spawn an item with one of them, and the items its
    paintjobs reach: those its lists spawn, or for the epic tier each item, as the game gives legendary gear the epic keyword.

    borrowed holds the other factions' lists its NPCs' gear comes through to that can spawn an item with one of its paintjobs. Its
    paintjobs reach their items too. copied holds the lists it gets a copy of: each borrowed list, each list in its own lists that
    leads to another faction's list, and each list in those that carries another faction's keyword or holds such a list. rivals holds
    the other factions' keywords the load order names, which its copies drop. rewired holds its own lists, NPCs, leveled NPCs and
    outfits that come to name a copy, and shared those of them that the faction gets a copy of."""
    faction: Faction
    paintjobs: frozenset[str]
    lists: frozenset[str]
    items: frozenset[str]
    borrowed: frozenset[str] = frozenset()
    rewired: frozenset[str] = frozenset()
    shared: frozenset[str] = frozenset()
    copied: frozenset[str] = frozenset()
    rivals: frozenset[str] = frozenset()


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
    spawning = {
        faction: {key for key, leveled_list in world.lists.items() if any(chosen.get(item, frozenset()) & paintjobs for item in leveled_list.items)}
        for faction, paintjobs in claimed.items()}
    lists_of = {faction: frozenset(key for key in spawning[faction] if owner[key] is faction) for faction in claimed}
    held = {key: leveled_list.held for key, leveled_list in world.lists.items()}
    tagged: list[Claim] = []
    for faction, paintjobs in claimed.items():
        lists = lists_of[faction]
        borrowable = frozenset(key for key in spawning[faction] if owner[key] not in (None, faction, config.epic))
        leads_to_borrowable = _leading(world.gear, borrowable)
        reaching = {key for key, its_users in users.items() if faction in its_users and leads_to_borrowable(key)}
        borrowed = borrowable & frozenset().union(*(world.gear[key] for key in reaching))
        # A leveled NPC gets a copy whoever uses it, as an NPC may take its face from it, and a copied NPC has none.
        shared = frozenset(key for key in reaching if users[key] != {faction} or key in leveled_npcs)
        rewired = frozenset(key for key in reaching if key in shared or world.gear[key] & (borrowed | shared))
        rivals = frozenset(other.keyword for other in config.factions if other is not faction and other.keyword)
        keyed = frozenset().union(*(its_lists for other, its_lists in lists_of.items() if other not in (faction, config.epic))) | {
            key for key, leveled_list in world.lists.items() if leveled_list.keywords & rivals}
        own = lists | {key for key, leveled_list in world.lists.items() if faction.keyword in leveled_list.keywords}
        leads_to_keyed = _leading(held, keyed, own)
        copied = _copied(held, borrowed | {inner for key in own for inner in held[key] if leads_to_keyed(inner)}, leads_to_keyed)
        tagged.append(Claim(
            faction=faction, paintjobs=paintjobs, lists=lists,
            items=frozenset(world.items) if faction is config.epic else frozenset().union(*(world.lists[key].items for key in lists | borrowed)),
            borrowed=borrowed, rewired=rewired | {key for key in own if held[key] & copied}, shared=shared, copied=copied, rivals=rivals))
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


def _leading(graph: Mapping[str, AbstractSet[str]], targets: AbstractSet[str], stops: AbstractSet[str] = frozenset()) -> Callable[[str], bool]:
    """Whether a key is one of the targets, or names one through the keys the graph gives it. A stop leads nowhere."""
    leads: dict[str, bool] = {}

    def leads_to(key: str) -> bool:
        if key not in leads:
            leads[key] = False
            leads[key] = key not in stops and (key in targets or any(leads_to(named) for named in graph.get(key, ())))
        return leads[key]

    return leads_to


def _copied(held: Mapping[str, frozenset[str]], tops: AbstractSet[str], leads_to_keyed: Callable[[str], bool]) -> frozenset[str]:
    """The lists at the top, and each list in one that leads to a keyed list."""
    copied = set(tops)
    stack = list(tops)
    while stack:
        for inner in held[stack.pop()]:
            if inner not in copied and leads_to_keyed(inner):
                copied.add(inner)
                stack.append(inner)
    return frozenset(copied)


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
