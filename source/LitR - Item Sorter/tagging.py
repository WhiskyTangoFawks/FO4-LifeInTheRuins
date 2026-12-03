"""Each item's tag, from the classification."""
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from world import World

CLASSIFICATION = Path(__file__).with_name('classification.toml')
WEAPON = 'weapon'
TAG = 'tag'
KEYWORDS = 'keywords'
LEADING_LABEL = re.compile(r'^\[[^\]]*\]\s*')


@dataclass(frozen=True)
class TagRule:
    """An item with all of keywords, as FormKeys, takes tag."""
    tag: str
    keywords: frozenset[str]


@dataclass(frozen=True)
class Rules:
    """weapon is in order: a weapon takes the tag of the first rule it matches, as the game picks a name from a rule set."""
    weapon: tuple[TagRule, ...]

    @classmethod
    def load(cls, path: Path, keyword_ids: Mapping[str, str]) -> 'Rules':
        return cls(tuple(_rule(path, entry, keyword_ids) for entry in _entries(path)))


@dataclass(frozen=True)
class Tagging:
    """Each item's and name override's tag, by FormKey: an item's as it spawns, a name override's that of the items it names. untagged
    holds the items no rule tags or whose naming rule group the world lacks, and the name overrides whose items do not share one tag.
    naming_rules holds each naming rule group's tag rules: those of the items it names."""
    naming_rules: Mapping[str, tuple[TagRule, ...]]
    items: Mapping[str, str]
    name_overrides: Mapping[str, str]
    untagged: frozenset[str]


def tag(world: World, rules: Rules) -> Tagging:
    items = {
        key: item_tag for key, item in world.items.items()
        if (item_tag := _tag_for(rules, item.keywords)) is not None and (item.naming_group is None or item.naming_group in world.naming_groups)}
    overrides: dict[str, str] = {}
    untagged = {key for key in world.items if key not in items}
    for override in world.name_overrides.values():
        tags = {items.get(key) for key in override.items}
        only = next(iter(tags)) if len(tags) == 1 else None
        if only is not None:
            overrides[override.form_key] = only
        elif override.items:
            untagged.add(override.form_key)
    naming_rules = {
        item.naming_group: rules.weapon for item in world.items.values() if item.naming_group is not None and item.naming_group in world.naming_groups}
    return Tagging(naming_rules, items, overrides, frozenset(untagged))


def label(item_tag: str) -> str:
    """A tag as a name shows it."""
    return f'[{item_tag}]'


def tagged(item_tag: str, name: str) -> str:
    """The name led by the tag, in place of a tag an earlier sorter gave it."""
    return f'{label(item_tag)} {LEADING_LABEL.sub("", name)}'


def tag_set(path: Path = CLASSIFICATION) -> frozenset[str]:
    """Every tag the classification can give."""
    return frozenset(_tag_name(path, entry) for entry in _entries(path))


def _tag_for(rules: Rules, keywords: frozenset[str]) -> str | None:
    return next((rule.tag for rule in rules.weapon if rule.keywords <= keywords), None)


def _entries(path: Path) -> list[dict[str, object]]:
    with path.open('rb') as file:
        data = tomllib.load(file)
    entries = data.get(WEAPON, [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise TypeError(f'{path}: {WEAPON} must be a list of tables.')
    return entries


def _tag_name(path: Path, entry: dict[str, object]) -> str:
    name = entry.get(TAG)
    if not isinstance(name, str) or not name:
        raise ValueError(f'{path}: each {WEAPON} rule needs a {TAG}.')
    return name


def _rule(path: Path, entry: dict[str, object], keyword_ids: Mapping[str, str]) -> TagRule:
    name, editor_ids = _tag_name(path, entry), entry.get(KEYWORDS)
    if not isinstance(editor_ids, list) or not editor_ids or not all(isinstance(editor_id, str) for editor_id in editor_ids):
        raise ValueError(f'{path}: {name} needs a list of {KEYWORDS} by EditorID.')
    missing = [editor_id for editor_id in editor_ids if editor_id not in keyword_ids]
    if missing:
        raise ValueError(f'{path}: {name} names keywords no plugin holds: {", ".join(missing)}.')
    return TagRule(name, frozenset(keyword_ids[editor_id] for editor_id in editor_ids))
