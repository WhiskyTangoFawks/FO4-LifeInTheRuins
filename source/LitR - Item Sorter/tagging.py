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
EXCEPTION, PREFIXES, REASON = 'exception', 'prefixes', 'reason'
TAG = 'tag'
KEYWORDS = 'keywords'
SLOTS = 'slots'
FLAGS = 'flags'
TRANSFORMS = 'transforms'
VALUABLE = 'Valuable'
VALUED_KINDS = (JUNK, MISCELLANEOUS)
RULE_FLAGS = {kind: FLAGS_BY_KIND.get(kind, frozenset()) | ({VALUABLE} if kind in VALUED_KINDS else frozenset()) for kind in KINDS}
FIRST_FORM_ID = 0x800
LEADING_LABEL = re.compile(r'^\[[^\]]*\]\s*(?=\S)')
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
class ExceptionRule:
    """The items and name overrides whose EditorIDs begin with one of prefixes take tag, or no tag where it is None."""
    prefixes: tuple[str, ...]
    tag: str | None


@dataclass(frozen=True)
class Rules:
    """by_kind holds each kind's rules in order: an item takes the tag of the first rule of its kind it matches, as the game picks a name
    from a rule set. exceptions win over them, the first that matches. other_race, valuable_worth and perk_magazine are
    classification.toml's settings of those names."""
    by_kind: Mapping[str, tuple[TagRule, ...]]
    other_race: str
    valuable_worth: float
    perk_magazine: str
    exceptions: tuple[ExceptionRule, ...]

    @classmethod
    def load(cls, path: Path, keyword_ids: Mapping[str, str], transform_ids: Mapping[str, str]) -> 'Rules':
        data = _data(path)
        valuable_worth, perk_magazine = data.get(VALUABLE_WORTH), data.get(PERK_MAGAZINE)
        if not isinstance(valuable_worth, int | float) or valuable_worth <= 0:
            raise ValueError(f'{path}: {VALUABLE_WORTH} needs a worth in caps for each unit of weight.')
        if not isinstance(perk_magazine, str) or not perk_magazine:
            raise ValueError(f'{path}: {PERK_MAGAZINE} needs a tag.')
        by_kind = {kind: tuple(_rule(path, kind, entry, keyword_ids, transform_ids) for entry in _entries(path, data, kind)) for kind in KINDS}
        other_race = _other_race(path, data)
        tags = {rule.tag for rules in by_kind.values() for rule in rules} | {other_race}
        return cls(by_kind, other_race, float(valuable_worth), perk_magazine, tuple(
            _exception(path, entry, tags) for entry in _entries(path, data, EXCEPTION)))


@dataclass(frozen=True)
class Tagging:
    """Each item's and name override's tag, by FormKey: an item's as it spawns, a name override's that of the items it names. untagged
    holds the items no rule tags or whose naming rule group the world lacks, and the name overrides whose items do not share one tag.
    naming_rules holds each naming rule group's tag rules: those of the items it names. The patch adds a keyword to an item the game
    names at runtime: to apparel, as no keyword shows an apparel item's slots, and to an item an exception tags. keywords holds each
    such keyword by its tag, as a FormKey in the patch, and item_keywords each item's, by the item's FormKey. issues holds the issue
    number the patch appends to an item's name, by FormKey."""
    naming_rules: Mapping[str, tuple[TagRule, ...]]
    items: Mapping[str, str]
    name_overrides: Mapping[str, str]
    untagged: frozenset[str]
    keywords: Mapping[str, str]
    item_keywords: Mapping[str, str]
    issues: Mapping[str, str]


def tag(world: World, rules: Rules) -> Tagging:
    """Fails where an exception's prefix begins no item's or name override's EditorID."""
    editor_ids = {key: named.editor_id for key, named in (*world.items.items(), *world.name_overrides.items())}
    stale = sorted({
        prefix for exception in rules.exceptions for prefix in exception.prefixes
        if not any(editor_id.startswith(prefix) for editor_id in editor_ids.values())})
    if stale:
        raise ValueError(f'No item or name override has an EditorID that begins with these exception prefixes: {", ".join(stale)}.')
    excepted = {
        key: exception for key, editor_id in editor_ids.items()
        if (exception := next((exception for exception in rules.exceptions if editor_id.startswith(exception.prefixes)), None))}
    nameable = {
        key: item for key, item in world.items.items() if item.naming_group is None or item.naming_group in world.naming_groups}
    items = {
        key: item_tag for key, item in nameable.items()
        if (item_tag := excepted[key].tag if key in excepted else _tag_for(rules, item)) is not None}
    untagged = {key for key in world.items if key not in items and key not in excepted}
    overrides: dict[str, str] = {}
    for key, override in world.name_overrides.items():
        tags = {items.get(item) for item in override.items}
        if key in excepted:
            if (excepted_tag := excepted[key].tag) is not None:
                overrides[key] = excepted_tag
        elif len(tags) == 1 and (only := next(iter(tags))) is not None:
            overrides[key] = only
        elif override.items:
            untagged.add(key)
    runtime = {key: world.items[key] for key in items if world.items[key].naming_group is not None}
    apparel_tags = {rule.tag for rule in rules.by_kind[APPAREL]} | {rules.other_race}
    keyword_tags = apparel_tags | {items[key] for key in runtime if key in excepted}
    keywords = {item_tag: f'{FIRST_FORM_ID + index:06X}:{PLUGIN}' for index, item_tag in enumerate(sorted(keyword_tags))}
    item_keywords = {key: keywords[items[key]] for key, item in runtime.items() if item.kind == APPAREL or key in excepted}
    by_keyword = {item_tag: TagRule(item_tag, frozenset({keyword})) for item_tag, keyword in keywords.items()}
    kinds: dict[str, set[str]] = {}
    excepted_tags: dict[str, set[str]] = {}
    for key, item in nameable.items():
        if item.naming_group is not None:
            kinds.setdefault(item.naming_group, set()).add(item.kind)
            if key in excepted and key in items:
                excepted_tags.setdefault(item.naming_group, set()).add(items[key])
    naming_rules = {group: tuple(dict.fromkeys((
        *(by_keyword[item_tag] for item_tag in sorted(excepted_tags.get(group, ()))),
        *(rules.by_kind[WEAPON] if WEAPON in found else ()),
        *(by_keyword[item_tag] for item_tag in sorted(apparel_tags) if APPAREL in found)))) for group, found in kinds.items()}
    issues = {
        key: issue.group(1) for key, item_tag in items.items()
        if item_tag == rules.perk_magazine and not DIGIT.search(world.items[key].name) and (issue := ISSUE.search(world.items[key].editor_id))}
    return Tagging(naming_rules, items, overrides, frozenset(untagged), keywords, item_keywords, issues)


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


def _exception(path: Path, entry: dict[str, object], tags: set[str]) -> ExceptionRule:
    prefixes, item_tag, reason = entry.get(PREFIXES), entry.get(TAG), entry.get(REASON)
    if not isinstance(prefixes, list) or not prefixes or not all(isinstance(prefix, str) and prefix for prefix in prefixes) \
            or not isinstance(reason, str) or not reason:
        raise ValueError(f'{path}: each {EXCEPTION} needs a list of EditorID {PREFIXES} and a {REASON}.')
    if item_tag is not None and item_tag not in tags:
        raise ValueError(f'{path}: an {EXCEPTION} names {item_tag}, a tag no rule gives.')
    return ExceptionRule(tuple(prefixes), item_tag if isinstance(item_tag, str) else None)


def _texts(path: Path, name: str, entry: dict[str, object], part: str) -> list[str]:
    texts = entry.get(part, [])
    if not isinstance(texts, list) or not all(isinstance(text, str) for text in texts):
        raise ValueError(f'{path}: {name} needs {part} as a list of names.')
    return texts
