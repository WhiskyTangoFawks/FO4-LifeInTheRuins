from naming import with_tags
from tagging import TagRule
from world import NameRule, NamingGroup

RULES = (TagRule('Heavy', frozenset({'H:Fallout4.esm'})), TagRule('Rifle', frozenset({'R:Fallout4.esm'})))
LEGENDARY = (NameRule('Violent', frozenset({'V:Fallout4.esm'}), 1000),)
BASE = (NameRule('Combat Rifle', frozenset({'C:Fallout4.esm'}), 10000),)


def test_the_tag_rules_come_first_in_their_order() -> None:
    group = with_tags(NamingGroup('G:Fallout4.esm', 'dn_CommonGun', (LEGENDARY, BASE)), RULES)

    assert group.rule_sets == (
        (NameRule('[Heavy]', frozenset({'H:Fallout4.esm'}), 0), NameRule('[Rifle]', frozenset({'R:Fallout4.esm'}), 0)), LEGENDARY, BASE)


def test_an_earlier_sorters_tags_give_way() -> None:
    earlier = (NameRule('[Baton]', frozenset({'B:Fallout4.esm'}), 0),)

    group = with_tags(NamingGroup('G:Fallout4.esm', 'dn_CommonMelee', (earlier, LEGENDARY)), RULES)

    assert group.rule_sets[1:] == (LEGENDARY,)
