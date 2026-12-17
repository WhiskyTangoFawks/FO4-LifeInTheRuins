"""Makes the patch: each item's tag in its name, in its naming rule group, or in its unique name override, the keywords apparel tag
rules match, each naming rule group in naming order, and the report of the run."""
import copy
import logging
from collections.abc import Iterator, Mapping
from pathlib import Path

import medit
from medit import JsonRecord, NewRecord

from naming import Naming, base_names, order
from tagging import CLASSIFICATION, LEADING_LABEL, Rules, Tagging, tag, tagged
from world import (
    INDEX,
    KEYWORDS,
    KYWD,
    NAME,
    NAMES,
    PLUGIN,
    RULE_SETS,
    TARGET_LANGUAGE,
    VALUE,
    NamingGroup,
    World,
    read,
    scripted_merges,
)

MOD = 'LitR - Item Sorter'
REPORT = Path(__file__).with_name('report.txt')
ENGLISH = 'English'
KEYWORD_PREFIX = 'LitR_ItemSorter_'

log = logging.getLogger('item_sorter')


def records(world: World, tagging: Tagging, naming: Naming) -> list[JsonRecord | NewRecord]:
    return [*_keywords(tagging), *_naming_groups(world, naming), *_items(world, tagging), *_name_overrides(world, tagging)]


def _keywords(tagging: Tagging) -> Iterator[NewRecord]:
    for item_tag, form_key in sorted(tagging.keywords.items()):
        yield NewRecord(KYWD, {'FormKey': form_key, 'EditorID': f'{KEYWORD_PREFIX}{item_tag}', 'Color': '#00FFFFFF', 'Type': 'None'})


def _naming_groups(world: World, naming: Naming) -> Iterator[JsonRecord]:
    for key, group in sorted(naming.groups.items()):
        body = copy.deepcopy(world.records[key].body)
        body[RULE_SETS] = _rule_sets(group)
        yield body


def _rule_sets(group: NamingGroup) -> list[JsonRecord]:
    return [{NAMES: [
        {NAME: _name(rule.text), **({KEYWORDS: sorted(rule.keywords)} if rule.keywords else {}), INDEX: rule.index}
        for rule in rule_set]} for rule_set in group.rule_sets]


def _items(world: World, tagging: Tagging) -> Iterator[JsonRecord]:
    """A runtime-named item's tag is its naming rule group's: apparel, and an item an exception tags, carries the keyword its tag rule
    matches, and drops a label an earlier sorter put in its name."""
    for key, item_tag in sorted(tagging.items.items()):
        item = world.items[key]
        if item.naming_group is not None and key not in tagging.item_keywords:
            continue
        body = copy.deepcopy(world.records[key].body)
        if item.naming_group is None:
            body[NAME] = _name(tagged(item_tag, item.name, tagging.issues.get(key)))
        else:
            body[KEYWORDS] = sorted({*(body.get(KEYWORDS) or []), tagging.item_keywords[key]})
            body[NAME] = _name(LEADING_LABEL.sub('', item.name))
        yield body


def _name_overrides(world: World, tagging: Tagging) -> Iterator[JsonRecord]:
    for key, item_tag in sorted(tagging.name_overrides.items()):
        override = world.name_overrides[key]
        body = copy.deepcopy(world.records[key].body)
        body[override.field] = _name(tagged(item_tag, override.name))
        yield body


def _name(text: str) -> JsonRecord:
    return {TARGET_LANGUAGE: ENGLISH, VALUE: text}


def report(world: World, tagging: Tagging, naming: Naming) -> list[str]:
    """Each item's and name override's tag, then what the run could not tag, then the naming rule groups it could not order, and
    those no item names and no merge places."""
    names = {**{key: item.editor_id for key, item in world.items.items()}, **{key: override.editor_id for key, override in world.name_overrides.items()}}
    tags: Mapping[str, str] = {**tagging.items, **tagging.name_overrides}
    lines = ['# Tags', *sorted(f'{item_tag}\t{names[key]}\t{key}' for key, item_tag in tags.items())]
    lines += ['', '# Untagged', *sorted(f'{names[key]}\t{key}' for key in tagging.untagged)]
    lines += ['', '# Unordered', *sorted(f'{naming.groups[key].editor_id}\t{key}\t{reason}' for key, reason in naming.unordered.items())]
    lines += ['', '# Unplaced', *sorted(f'{world.records[key].editor_id}\t{key}' for key in world.unplaced)]
    return lines


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    world = read(scripted_merges())
    tagging = tag(world, Rules.load(CLASSIFICATION, world.keyword_ids, world.transform_ids))
    naming = order(world.naming_groups, tagging.naming_rules, base_names())
    plugin = medit.make_patch_plugin(PLUGIN, MOD, records(world, tagging, naming), flags=[], replace=True)
    for diagnostic in plugin.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    REPORT.write_text('\n'.join(report(world, tagging, naming)) + '\n', encoding='utf-8')
    log.info('%d tagged, %d untagged, %d naming rule groups unordered', len(tagging.items) + len(tagging.name_overrides), len(tagging.untagged),
             len(naming.unordered))


if __name__ == '__main__':
    main()
