"""The naming order of each naming rule group, with the tagging's tag rules."""
import tomllib
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from tagging import TagRule, label
from world import NameRule, NamingGroup, RuleSet

BASE_NAME = '*'
BASE_NAMES = Path(__file__).with_name('base_names.toml')
BASE_NAME_TABLE, GROUP, RULE_SETS, REASON = 'base_name', 'group', 'rule_sets', 'reason'
PIPE = '| '
NO_BASE_NAME = 'No rule set holds *, the base name the item gives, and base_names.toml declares none.'
NAMES_ITEMS = 'It merges into another group, and items name it too.'
MERGED_INTO = 'It merges into another group, and groups merge into it.'
UNORDERED_CLUSTER = 'It shares a merged group with a group the run cannot order the same way.'


@dataclass(frozen=True)
class Naming:
    """Each naming rule group as the patch writes it, by FormKey. unordered holds each group the run cannot order, with the reason:
    it keeps the winning copy's order after the tag rules."""
    groups: Mapping[str, NamingGroup]
    unordered: Mapping[str, str]


Base = tuple[int, ...]


def order(groups: Mapping[str, NamingGroup], rules: Mapping[str, Sequence[TagRule]], declared: Mapping[str, Base]) -> Naming:
    """rules holds each group's tag rules. declared holds the base name of a group by EditorID, in place of the one * gives. The game
    merges a group's sources into it by rule set position, so a source moves as the groups it merges into do. Groups that share a
    source are ordered together or not at all."""
    _check(groups, declared)
    merged_into: dict[str, set[str]] = {}
    for key, group in groups.items():
        for source in group.sources:
            merged_into.setdefault(source, set()).add(key)
    written: dict[str, NamingGroup] = {}
    unordered: dict[str, str] = {}
    for cluster in _clusters(groups, merged_into):
        sources = {source for key in cluster for source in groups[key].sources}
        bases = {key: declared.get(groups[key].editor_id) or _base_name(_merged(groups, groups[key])) for key in cluster}
        width = max((len(base) for base in bases.values() if base is not None), default=0)
        reasons = {key: NO_BASE_NAME for key, base in bases.items() if base is None}
        reasons |= {source: NAMES_ITEMS for source in sources if source in rules}
        reasons |= {source: MERGED_INTO for source in sources if groups[source].sources}
        if reasons or _misplaced(groups, sources, merged_into, bases, width):
            unordered |= dict.fromkeys(cluster, UNORDERED_CLUSTER) | reasons
            bases, width = dict.fromkeys(cluster), 0
        for key in cluster | sources:
            base = bases[key] if key in cluster else bases[min(merged_into[key])]
            written[key] = _arranged(groups[key], base, width, _tags(rules.get(key, ())))
    return Naming(written, unordered)


def _check(groups: Mapping[str, NamingGroup], declared: Mapping[str, Base]) -> None:
    """A declared base name stands only where no rule set holds *, and only on rule sets the group holds."""
    by_editor_id = {group.editor_id: group for group in groups.values()}
    unknown = sorted(set(declared) - by_editor_id.keys())
    if unknown:
        raise ValueError(f'No item names the naming rule groups a base name is declared for: {", ".join(unknown)}.')
    for editor_id, base in declared.items():
        merged = _merged(groups, by_editor_id[editor_id])
        if _base_name(merged) is not None:
            raise ValueError(f'{editor_id} holds *, so its base name needs no declaring.')
        if any(not 0 <= index < len(merged) or not merged[index] for index in base):
            raise ValueError(f'{editor_id} holds no rule set at each of the positions its base name declares: {list(base)}.')


def _clusters(groups: Mapping[str, NamingGroup], merged_into: Mapping[str, set[str]]) -> Iterator[set[str]]:
    seen: set[str] = set()
    for key in sorted(groups):
        if key in seen or key in merged_into:
            continue
        cluster: set[str] = set()
        frontier = [key]
        while frontier:
            current = frontier.pop()
            if current not in cluster:
                cluster.add(current)
                frontier += [other for source in groups[current].sources for other in merged_into[source]]
        seen |= cluster
        yield cluster


def _merged(groups: Mapping[str, NamingGroup], group: NamingGroup) -> list[RuleSet]:
    """The group's rule sets as the game holds them once its sources merge in."""
    merged = [*group.rule_sets]
    for source in group.sources:
        for index, rule_set in enumerate(groups[source].rule_sets):
            merged += [()] * (index + 1 - len(merged))
            merged[index] += rule_set
    return merged


def _base_name(rule_sets: Sequence[RuleSet]) -> Base | None:
    """The rule set that holds *, and those after it, as a name puts the words for what the item is last."""
    start = next((index for index, rule_set in enumerate(rule_sets) if any(rule.text == BASE_NAME for rule in rule_set)), None)
    end = max((index for index, rule_set in enumerate(rule_sets) if rule_set), default=-1)
    return None if start is None else tuple(range(start, end + 1))


def _misplaced(
        groups: Mapping[str, NamingGroup], sources: set[str], merged_into: Mapping[str, set[str]], bases: Mapping[str, Base | None],
        width: int) -> bool:
    """Whether a source's rule set would go to different places in the groups it merges into."""
    for source in sources:
        for index, rule_set in enumerate(groups[source].rule_sets):
            if rule_set and len({_place(index, bases[key], width) for key in merged_into[source]}) > 1:
                return True
    return False


def _place(index: int, base: Base | None, width: int) -> int:
    """Where a rule set goes: the tag rules first, then the base name, then the descriptors past the widest base name of its cluster,
    so a source merged into several groups lands in the same place in each."""
    return 1 + base.index(index) if base is not None and index in base else 1 + width + index


def _tags(rules: Sequence[TagRule]) -> RuleSet:
    return tuple(NameRule(label(rule.tag), rule.keywords, 0) for rule in rules)


def _arranged(group: NamingGroup, base: Base | None, width: int, tags: RuleSet) -> NamingGroup:
    placed: dict[int, RuleSet] = {}
    for index, rule_set in enumerate(group.rule_sets):
        if rule_set:
            place = _place(index, base, width)
            placed[place] = _piped(rule_set) if base is not None and place > width else rule_set
    return replace(group, rule_sets=(tags, *(placed.get(place, ()) for place in range(1, max(placed, default=0) + 1))))


def _piped(rule_set: RuleSet) -> RuleSet:
    return tuple(replace(rule, text=f'{PIPE}{rule.text}') if rule.text else rule for rule in rule_set)


def base_names(path: Path = BASE_NAMES) -> dict[str, Base]:
    """The base names the records cannot show, by naming rule group EditorID."""
    with path.open('rb') as file:
        entries = tomllib.load(file).get(BASE_NAME_TABLE, [])
    if not isinstance(entries, list) or not all(
            isinstance(entry, dict) and isinstance(entry.get(GROUP), str) and isinstance(entry.get(REASON), str) and entry[REASON]
            and isinstance(entry.get(RULE_SETS), list) and entry[RULE_SETS] and all(isinstance(index, int) for index in entry[RULE_SETS])
            for entry in entries):
        raise ValueError(f'{path}: each {BASE_NAME_TABLE} needs a {GROUP}, its {RULE_SETS} by position and a {REASON}.')
    return {entry[GROUP]: tuple(entry[RULE_SETS]) for entry in entries}
