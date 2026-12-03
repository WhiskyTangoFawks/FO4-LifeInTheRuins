"""Each paintjob's tier or factions, each leveled list's faction, and each faction's power armor suits."""
from collections.abc import Callable, Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field

from medit import JsonRecord

from table import Table
from world import (
    DEFAULT,
    FURN,
    INCLUDED_MOD,
    INCLUDES,
    KEYWORDS,
    LVLN,
    OBJECT_TEMPLATES,
    PARENT_TEMPLATE,
    Config,
    Faction,
    Paintjob,
    World,
)

DEFAULT_TIER = 'Default'


@dataclass(frozen=True)
class Claim:
    """The paintjobs a faction or the epic tier claims, its leveled lists that can spawn an item with one of them, and the items its
    paintjobs reach: those its lists spawn, or for the epic tier each item, as the game gives legendary gear the epic keyword. Power armor
    is no such item: a suit wears its paintjobs through suits, which gives each furniture its NPCs use the paintjobs its suit's copies
    wear.

    borrowed holds the other factions' lists its NPCs' gear comes through to that can spawn an item with one of its paintjobs. Its
    paintjobs reach their items too. copied holds the lists it gets a copy of: each borrowed list, each list in its own lists that
    leads to another faction's list, and each list in those that carries another faction's keyword or holds such a list. rivals holds
    the other factions' keywords the load order names, which its copies drop. rewired holds its own lists, NPCs, leveled NPCs and
    outfits that come to name a copy, and its furniture, and shared those of them that the faction gets a copy of."""
    faction: Faction
    paintjobs: frozenset[str]
    lists: frozenset[str]
    items: frozenset[str]
    borrowed: frozenset[str] = frozenset()
    rewired: frozenset[str] = frozenset()
    shared: frozenset[str] = frozenset()
    copied: frozenset[str] = frozenset()
    rivals: frozenset[str] = frozenset()
    suits: Mapping[str, frozenset[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class Claims:
    """The default tier's paintjobs, and the claims of the tiers whose paintjobs go into templates tagged with a keyword: the epic tier,
    then each faction."""
    default: frozenset[str]
    tagged: tuple[Claim, ...]

    def craft_only(self, chosen: Table) -> frozenset[str]:
        """The paintjobs items get that reach no item in the world."""
        reached = set().union(*(paintjobs for each in self.tagged for paintjobs in each.suits.values()))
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
    power_armor = frozenset(key for key, item in world.items.items() if item.is_power_armor)
    users = _users(world.gear, {
        npc: next((faction for faction in config.factions if faction.game_factions & game_factions), None)
        for npc, game_factions in world.npc_factions.items()})
    leveled_npcs = {key for key, record in world.records.items() if record.record_type == LVLN}
    furniture = {key for key, record in world.records.items() if record.record_type == FURN}
    spawning = {
        faction: {
            key for key, leveled_list in world.lists.items()
            if any(chosen.get(item, frozenset()) & paintjobs for item in leveled_list.items - power_armor)}
        for faction, paintjobs in claimed.items()}
    lists_of = {faction: frozenset(key for key in spawning[faction] if owner[key] is faction) for faction in claimed}
    held = {key: leveled_list.held for key, leveled_list in world.lists.items()}
    tagged: list[Claim] = []
    for faction, paintjobs in claimed.items():
        lists = lists_of[faction]
        borrowable = frozenset(key for key in spawning[faction] if owner[key] not in (None, faction, config.epic))
        stands = {key for key, its_users in users.items() if faction in its_users and key in furniture}
        suits = {stand: worn for stand in sorted(stands) if (worn := _worn(suit_children(world, chosen, default, stand, paintjobs)))}
        suited = frozenset(suits)
        leads_to_borrowable = _leading(world.gear, borrowable | suited)
        reaching = {key for key, its_users in users.items() if faction in its_users and leads_to_borrowable(key)}
        borrowed = borrowable & frozenset().union(*(world.gear[key] for key in reaching))
        # A leveled NPC gets a copy whoever uses it, as an NPC may take its face from it, and a copied NPC has none.
        shared = frozenset(key for key in reaching if users[key] != {faction} or key in leveled_npcs)
        rewired = frozenset(key for key in reaching if key in shared | suited or world.gear[key] & (borrowed | shared))
        rivals = frozenset(other.keyword for other in config.factions if other is not faction and other.keyword)
        keyed = frozenset().union(*(its_lists for other, its_lists in lists_of.items() if other not in (faction, config.epic))) | {
            key for key, leveled_list in world.lists.items() if leveled_list.keywords & rivals}
        own = lists | {key for key, leveled_list in world.lists.items() if faction.keyword in leveled_list.keywords}
        leads_to_keyed = _leading(held, keyed, own)
        copied = _copied(held, borrowed | {inner for key in own for inner in held[key] if leads_to_keyed(inner)}, leads_to_keyed)
        tagged.append(Claim(
            faction=faction, paintjobs=paintjobs, lists=lists,
            items=(frozenset(world.items) if faction is config.epic else frozenset().union(*(world.lists[key].items for key in lists | borrowed)))
            - power_armor,
            borrowed=borrowed, rewired=rewired | {key for key in own if held[key] & copied}, shared=shared, copied=copied, rivals=rivals,
            suits=suits))
    return Claims(default, tuple(tagged))


def suit_children(world: World, chosen: Table, defaults: frozenset[str], stand: str, paintjobs: frozenset[str]) -> dict[str, dict[int, frozenset[str]]]:
    """For each power armor piece the furniture's lists spawn, by each base template the keywords on its way can pick, the paintjobs that
    a child of that template tagged with their keyword would add: those of the paintjobs the piece gets, on a slot where the template
    sets no look, that it does not hold. A piece whose base templates no keyword on its way picks can take any of them."""
    children: dict[str, dict[int, frozenset[str]]] = {}
    spawned: dict[str, frozenset[str]] = {}
    for set_list in world.gear[stand] & world.lists.keys():
        for piece, on_the_way in world.spawned_with(set_list).items():
            spawned[piece] = spawned.get(piece, frozenset()) | on_the_way
    for piece, on_the_way in spawned.items():
        given = chosen.get(piece, frozenset())
        if not world.items[piece].is_power_armor or not given & paintjobs:
            continue
        templates: list[JsonRecord] = world.records[piece].body.get(OBJECT_TEMPLATES) or [{DEFAULT: True}]
        bases = [index for index, template in enumerate(templates) if PARENT_TEMPLATE not in template]
        picked = [index for index in bases if on_the_way & set(templates[index].get(KEYWORDS, []))] or bases
        for index in picked:
            template = templates[index]
            held = {include.get(INCLUDED_MOD) for include in template.get(INCLUDES, [])}
            looks = look_slots(world, template, given & defaults)
            if added := frozenset(key for key in given & paintjobs if key not in held and world.paintjobs[key].slot not in looks):
                children.setdefault(piece, {})[index] = added
    return children


def _worn(children: Mapping[str, Mapping[int, frozenset[str]]]) -> frozenset[str]:
    return frozenset().union(*(added for by_base in children.values() for added in by_base.values()))


def look_slots(world: World, template: JsonRecord, defaults: frozenset[str]) -> set[str]:
    """The slots on which a template sets how the item looks. A keyword picks such a template. On each such slot it keeps an OMOD its
    author put there, as the default paintjobs do not include it, and the OMOD is no "no paint"."""
    if not template.get(KEYWORDS):
        return set()
    slots: set[str] = set()
    for include in template.get(INCLUDES, []):
        key = include.get(INCLUDED_MOD)
        paintjob = world.paintjobs.get(key)
        slot = world.slot_of(key)
        if slot and key not in defaults and not (paintjob and paintjob.is_no_paint):
            slots.add(slot)
    return slots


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
