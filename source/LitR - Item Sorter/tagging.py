"""Each item's tag, from the classification."""
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from world import (
    APPAREL,
    FLAGS_BY_KIND,
    JUNK,
    KINDS,
    MISCELLANEOUS,
    PLUGIN,
    SLOT_NAMES,
    WEAPON,
    Item,
    World,
)

CLASSIFICATION = Path(__file__).with_name('classification.toml')
OTHER_RACE = 'other_race'
VALUABLE_WORTH = 'valuable_worth'
PERK_MAGAZINE = 'perk_magazine'
NO_TAG, PREFIX, REASON = 'no_tag', 'prefix', 'reason'
TAG = 'tag'
KEYWORDS = 'keywords'
SLOTS = 'slots'
FLAGS = 'flags'
TRANSFORMS = 'transforms'
VALUABLE = 'Valuable'
VALUED_KINDS = (JUNK, MISCELLANEOUS)
RULE_FLAGS = {kind: FLAGS_BY_KIND.get(kind, frozenset()) | ({VALUABLE} if kind in VALUED_KINDS else frozenset()) for kind in KINDS}
FIRST_FORM_ID = 0x800
LEADING_LABEL = re.compile(r'^\[[^\]]*\]\s*')
ISSUE = re.compile(r'(\d+)$')
DIGIT = re.compile(r'\d')


@dataclass(frozen=True)
class TagRule:
    """An item with all of keywords, as FormKeys, all of flags and all of slots, and one of transforms, as FormKeys, where the rule
    names any, takes tag."""
    tag: str
    keywords: frozenset[str]
    flags: frozenset[str] = frozenset()
    slots: frozenset[str] = frozenset()
    transforms: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Rules:
    """by_kind holds each kind's rules in order: an item takes the tag of the first rule of its kind it matches, as the game picks a name
    from a rule set. other_race, valuable_worth, perk_magazine and no_tag are classification.toml's settings of those names, no_tag by
    EditorID prefix."""
    by_kind: Mapping[str, tuple[TagRule, ...]]
    other_race: str
    valuable_worth: float
    perk_magazine: str
    no_tag: tuple[str, ...]

    @classmethod
    def load(cls, path: Path, keyword_ids: Mapping[str, str], transform_ids: Mapping[str, str]) -> 'Rules':
        data = _data(path)
        valuable_worth, perk_magazine = data.get(VALUABLE_WORTH), data.get(PERK_MAGAZINE)
        if not isinstance(valuable_worth, int | float) or valuable_worth <= 0:
            raise ValueError(f'{path}: {VALUABLE_WORTH} needs a worth in caps for each unit of weight.')
        if not isinstance(perk_magazine, str) or not perk_magazine:
            raise ValueError(f'{path}: {PERK_MAGAZINE} needs a tag.')
        no_tag = _entries(path, data, NO_TAG)
        if not all(isinstance(entry.get(PREFIX), str) and entry[PREFIX] and isinstance(entry.get(REASON), str) and entry[REASON]
                   for entry in no_tag):
            raise ValueError(f'{path}: each {NO_TAG} needs a {PREFIX} and a {REASON}.')
        return cls(
            {kind: tuple(_rule(path, kind, entry, keyword_ids, transform_ids) for entry in _entries(path, data, kind)) for kind in KINDS},
            _other_race(path, data), float(valuable_worth), perk_magazine, tuple(str(entry[PREFIX]) for entry in no_tag))


@dataclass(frozen=True)
class Tagging:
    """Each item's and name override's tag, by FormKey: an item's as it spawns, a name override's that of the items it names. untagged
    holds the items no rule tags or whose naming rule group the world lacks, and the name overrides whose items do not share one tag.
    naming_rules holds each naming rule group's tag rules: those of the items it names. keywords holds, by apparel tag, the keyword the
    patch adds to apparel the game names at runtime, as a FormKey in the patch, as no keyword shows an apparel item's slots. issues
    holds the issue number the patch appends to an item's name, by FormKey."""
    naming_rules: Mapping[str, tuple[TagRule, ...]]
    items: Mapping[str, str]
    name_overrides: Mapping[str, str]
    untagged: frozenset[str]
    keywords: Mapping[str, str]
    issues: Mapping[str, str]


def tag(world: World, rules: Rules) -> Tagging:
    keywords = {
        apparel_tag: f'{FIRST_FORM_ID + index:06X}:{PLUGIN}'
        for index, apparel_tag in enumerate(sorted({rule.tag for rule in rules.by_kind[APPAREL]} | {rules.other_race}))}
    carried = {key: item for key, item in world.items.items() if not item.editor_id.startswith(rules.no_tag)}
    items = {
        key: item_tag for key, item in carried.items()
        if (item_tag := _tag_for(rules, item)) is not None and (item.naming_group is None or item.naming_group in world.naming_groups)}
    overrides: dict[str, str] = {}
    untagged = {key for key in carried if key not in items}
    for override in world.name_overrides.values():
        tags = {items.get(key) for key in override.items}
        only = next(iter(tags)) if len(tags) == 1 else None
        if only is not None:
            overrides[override.form_key] = only
        elif override.items:
            untagged.add(override.form_key)
    kinds: dict[str, set[str]] = {}
    for item in world.items.values():
        if item.naming_group is not None and item.naming_group in world.naming_groups:
            kinds.setdefault(item.naming_group, set()).add(item.kind)
    apparel = tuple(TagRule(apparel_tag, frozenset({keyword})) for apparel_tag, keyword in keywords.items())
    naming_rules = {
        group: (*(rules.by_kind[WEAPON] if WEAPON in found else ()), *(apparel if APPAREL in found else ())) for group, found in kinds.items()}
    issues = {
        key: issue.group(1) for key, item_tag in items.items()
        if item_tag == rules.perk_magazine and not DIGIT.search(world.items[key].name) and (issue := ISSUE.search(world.items[key].editor_id))}
    return Tagging(naming_rules, items, overrides, frozenset(untagged), keywords, issues)


def label(item_tag: str) -> str:
    """A tag as a name shows it."""
    return f'[{item_tag}]'


def tagged(item_tag: str, name: str, issue: str | None = None) -> str:
    """The name led by the tag, in place of a tag an earlier sorter gave it, and followed by its issue number."""
    return f'{label(item_tag)} {LEADING_LABEL.sub("", name)}' + (f' #{issue}' if issue else '')


def tag_set(path: Path = CLASSIFICATION) -> frozenset[str]:
    """Every tag the classification can give."""
    data = _data(path)
    return frozenset(_tag_name(path, kind, entry) for kind in KINDS for entry in _entries(path, data, kind)) | {_other_race(path, data)}


def _tag_for(rules: Rules, item: Item) -> str | None:
    if item.kind == APPAREL and not item.wearable:
        return rules.other_race
    valuable = item.kind in VALUED_KINDS and item.weight > 0 and item.value >= rules.valuable_worth * item.weight
    flags = item.flags | ({VALUABLE} if valuable else set())
    return next((
        rule.tag for rule in rules.by_kind[item.kind]
        if rule.keywords <= item.keywords and rule.flags <= flags and rule.slots <= item.slots
        and (not rule.transforms or item.preview_transform in rule.transforms)), None)


def _data(path: Path) -> dict[str, object]:
    with path.open('rb') as file:
        return tomllib.load(file)


def _entries(path: Path, data: Mapping[str, object], kind: str) -> list[dict[str, object]]:
    entries = data.get(kind, [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise TypeError(f'{path}: {kind} must be a list of tables.')
    return entries


def _other_race(path: Path, data: Mapping[str, object]) -> str:
    name = data.get(OTHER_RACE)
    if not isinstance(name, str) or not name:
        raise ValueError(f'{path}: {OTHER_RACE} needs a tag.')
    return name


def _tag_name(path: Path, kind: str, entry: dict[str, object]) -> str:
    name = entry.get(TAG)
    if not isinstance(name, str) or not name:
        raise ValueError(f'{path}: each {kind} rule needs a {TAG}.')
    return name


def _rule(path: Path, kind: str, entry: dict[str, object], keyword_ids: Mapping[str, str], transform_ids: Mapping[str, str]) -> TagRule:
    name = _tag_name(path, kind, entry)
    editor_ids, flags, slots, transforms = (_texts(path, name, entry, part) for part in (KEYWORDS, FLAGS, SLOTS, TRANSFORMS))
    if kind == WEAPON and not editor_ids:
        raise ValueError(f'{path}: {name} needs a list of {KEYWORDS} by EditorID.')
    for field_name, names, ids in ((KEYWORDS, editor_ids, keyword_ids), (TRANSFORMS, transforms, transform_ids)):
        missing = [editor_id for editor_id in names if editor_id not in ids]
        if missing:
            raise ValueError(f'{path}: {name} names {field_name} no plugin holds: {", ".join(missing)}.')
    unknown = sorted(set(slots) - SLOT_NAMES)
    if unknown:
        raise ValueError(f'{path}: {name} names slots the game lacks: {", ".join(unknown)}.')
    unknown = sorted(set(flags) - RULE_FLAGS[kind])
    if unknown:
        raise ValueError(f'{path}: {name} names flags the {kind} kind lacks: {", ".join(unknown)}.')
    return TagRule(
        name, frozenset(keyword_ids[editor_id] for editor_id in editor_ids), frozenset(flags), frozenset(slots),
        frozenset(transform_ids[editor_id] for editor_id in transforms))


def _texts(path: Path, name: str, entry: dict[str, object], part: str) -> list[str]:
    texts = entry.get(part, [])
    if not isinstance(texts, list) or not all(isinstance(text, str) for text in texts):
        raise ValueError(f'{path}: {name} needs {part} as a list of names.')
    return texts
