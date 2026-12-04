from pathlib import Path

import pytest

from naming import (
    MERGED_INTO,
    NAMES_ITEMS,
    NO_BASE_NAME,
    UNORDERED_CLUSTER,
    Naming,
    base_names,
    order,
)
from tagging import TagRule
from world import NameRule, NamingGroup

RULES = (TagRule('Heavy', frozenset({'H:Fallout4.esm'})), TagRule('Rifle', frozenset({'R:Fallout4.esm'})))
TAGS = (NameRule('[Heavy]', frozenset({'H:Fallout4.esm'}), 0), NameRule('[Rifle]', frozenset({'R:Fallout4.esm'}), 0))
GUN, MELEE, ARMOR, UPDATE = 'G:Fallout4.esm', 'M:Fallout4.esm', 'A:Fallout4.esm', 'U:DLC.esm'


def rules(*texts: str) -> tuple[NameRule, ...]:
    return tuple(NameRule(text, frozenset({f'{text}:Fallout4.esm'}), 1000) for text in texts)


def piped(*texts: str) -> tuple[NameRule, ...]:
    return tuple(NameRule(f'| {text}' if text else text, rule.keywords, rule.index) for text, rule in zip(texts, rules(*texts), strict=True))


def group(form_key: str, *rule_sets: tuple[NameRule, ...], sources: frozenset[str] = frozenset()) -> NamingGroup:
    return NamingGroup(form_key, form_key.partition(':')[0], rule_sets, sources)


def run(*groups: NamingGroup) -> Naming:
    return order({named.form_key: named for named in groups}, {GUN: RULES, MELEE: RULES}, {})


def test_the_tags_lead_then_the_base_name_then_each_descriptor_after_a_pipe() -> None:
    naming = run(group(GUN, rules('Violent'), rules('Hardened', ''), rules('Combat Rifle', '*'), rules('Rifle'), ()))

    assert naming.groups[GUN].rule_sets == (
        TAGS, rules('Combat Rifle', '*'), rules('Rifle'), piped('Violent'), piped('Hardened', ''))
    assert naming.unordered == {}


def test_a_group_with_no_base_name_keeps_its_order_after_the_tags_and_is_named() -> None:
    naming = run(group(GUN, rules('Winterized'), rules('T-60b'), rules('Helmet')))

    assert naming.groups[GUN].rule_sets == (TAGS, rules('Winterized'), rules('T-60b'), rules('Helmet'))
    assert naming.unordered == {GUN: NO_BASE_NAME}


def test_a_group_merged_into_another_moves_with_it_and_takes_no_tags() -> None:
    naming = run(
        group(GUN, rules('Violent'), rules('*'), sources=frozenset({UPDATE})),
        group(UPDATE, rules('Recon'), rules('Handmade')))

    assert naming.groups[UPDATE].rule_sets == ((), rules('Handmade'), piped('Recon'))


def test_a_group_merged_into_two_lands_where_both_put_their_descriptors() -> None:
    naming = run(
        group(GUN, rules('Violent'), rules('Hardened'), rules('*'), rules('Rifle'), sources=frozenset({UPDATE})),
        group(MELEE, rules('Violent'), rules('Black'), rules('*'), sources=frozenset({UPDATE})),
        group(UPDATE, rules('Blazing')))

    assert naming.groups[UPDATE].rule_sets == ((), (), (), piped('Blazing'))
    assert naming.groups[GUN].rule_sets[3] == naming.groups[MELEE].rule_sets[3] == piped('Violent')
    assert naming.groups[MELEE].rule_sets[2] == ()


def test_groups_that_would_take_a_merged_rule_set_to_different_places_keep_their_order_and_are_named() -> None:
    naming = run(
        group(GUN, rules('Violent'), rules('*'), sources=frozenset({UPDATE})),
        group(MELEE, rules('*'), rules('Black'), sources=frozenset({UPDATE})),
        group(UPDATE, rules('Blazing')))

    assert naming.groups[UPDATE].rule_sets == ((), rules('Blazing'))
    assert naming.groups[GUN].rule_sets == (TAGS, rules('Violent'), rules('*'))
    assert naming.unordered == {GUN: UNORDERED_CLUSTER, MELEE: UNORDERED_CLUSTER}


def test_a_group_no_item_with_tag_rules_names_takes_no_tag_rules() -> None:
    assert run(group(ARMOR, rules('Shadowed'), rules('*'))).groups[ARMOR].rule_sets == ((), rules('*'), piped('Shadowed'))


def test_a_merged_group_items_name_too_is_named_with_its_groups() -> None:
    naming = run(group(ARMOR, rules('*'), sources=frozenset({GUN})), group(GUN, rules('Violent')))

    assert naming.unordered == {ARMOR: UNORDERED_CLUSTER, GUN: NAMES_ITEMS}
    assert naming.groups[GUN].rule_sets == (TAGS, rules('Violent'))


def test_a_merged_group_that_takes_merges_of_its_own_is_named_with_its_groups() -> None:
    naming = run(group(ARMOR, rules('*'), sources=frozenset({UPDATE})), group(UPDATE, rules('Violent'), sources=frozenset({MELEE})),
                 group(MELEE, rules('Black')))

    assert naming.unordered == {ARMOR: UNORDERED_CLUSTER, UPDATE: MERGED_INTO}


def test_a_declared_base_name_orders_a_group_with_no_star_and_may_skip_rule_sets() -> None:
    power_armor = group(ARMOR, rules('Winterized'), rules('T-60b'), rules('of the Lucky'), rules('Helmet'))

    naming = order({ARMOR: power_armor}, {}, {'A': (1, 3)})

    assert naming.groups[ARMOR].rule_sets == ((), rules('T-60b'), rules('Helmet'), piped('Winterized'), (), piped('of the Lucky'))
    assert naming.unordered == {}


def test_a_declared_base_name_for_a_group_no_item_names_fails_the_run() -> None:
    with pytest.raises(ValueError, match='dn_Gone'):
        order({}, {}, {'dn_Gone': (0,)})


def test_a_declared_base_name_makes_a_trailing_rule_set_a_descriptor_in_a_group_that_holds_a_star() -> None:
    naming = order({ARMOR: group(ARMOR, rules('Shadowed'), rules('*'), rules('Aqua'))}, {}, {'A': (1,)})

    assert naming.groups[ARMOR].rule_sets == ((), rules('*'), piped('Shadowed'), (), piped('Aqua'))


@pytest.mark.parametrize('base', [(0, 1), (0, 2), (-1,)])
def test_a_declared_base_name_on_a_rule_set_the_group_lacks_fails_the_run(base: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match='positions'):
        order({ARMOR: group(ARMOR, rules('T-60b'), ())}, {}, {'A': base})


def test_the_declared_base_names_are_read_by_group_with_their_reasons(tmp_path: Path) -> None:
    path = tmp_path / 'base_names.toml'
    path.write_text('[[base_name]]\ngroup = "dn_PowerArmor"\nrule_sets = [2, 3]\nreason = "The model and the part."\n')

    assert base_names(path) == {'dn_PowerArmor': (2, 3)}


def test_a_declared_base_name_with_no_reason_fails_the_read(tmp_path: Path) -> None:
    path = tmp_path / 'base_names.toml'
    path.write_text('[[base_name]]\ngroup = "dn_PowerArmor"\nrule_sets = [2, 3]\n')

    with pytest.raises(ValueError, match='reason'):
        base_names(path)
