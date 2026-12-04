from pathlib import Path
from xml.etree import ElementTree

from fis import (
    CONFIG,
    TAG_CONFIGURATION,
    TAG_GROUPS,
    Config,
    Icon,
    TagGroup,
    problems,
    write,
)
from tagging import tag_set


def test_every_tag_the_classification_gives_has_an_icon_and_one_tag_group() -> None:
    assert problems(tag_set(), Config.load(CONFIG)) == []


def test_a_tag_with_no_icon_and_no_group_is_a_problem() -> None:
    config = Config(frozenset(), frozenset(), {}, {}, (), {})

    assert problems(frozenset({'Heavy'}), config) == ['Heavy has no icon', 'Heavy is in no tag group']


def test_a_tag_fis_groups_needs_no_litr_tag_group() -> None:
    assert problems(frozenset({'Food'}), Config(frozenset({'Food'}), frozenset({'Food'}), {}, {}, (), {})) == []


def test_the_add_ons_give_litrs_icons_and_set_the_weapon_and_apparel_tabs(tmp_path: Path) -> None:
    config = Config(frozenset({'Pistol', 'Torso'}), frozenset(), {'Heavy': Icon('M8r.WpnHeavy.Minigun', 'WeaponHeavy')}, {
        'weapons': (TagGroup('litr_pistols', 'Pistols', 'Pistol', ('Pistol',)), TagGroup('litr_heavies', 'Heavy', 'Heavy', ('Heavy',))),
        'apparel': (TagGroup('litr_torso', 'Torso', 'Torso', ('Torso',)),)}, (), {})

    write(tmp_path, frozenset({'Pistol', 'Heavy', 'Torso'}), config)

    tags = ElementTree.parse(tmp_path / TAG_CONFIGURATION).getroot()
    groups = ElementTree.parse(tmp_path / TAG_GROUPS).getroot()
    assert [tag.attrib for tag in tags.iter('tag')] == [{'keyword': 'Heavy', 'icon': 'M8r.WpnHeavy.Minigun', 'colorname': 'WeaponHeavy'}]
    assert [(tab.attrib['id'], tab.attrib['taggroups']) for tab in groups.iter('tab')] == [
        ('pip_weapons', 'all,litr_pistols,litr_heavies'), ('pip_apparel', 'all,litr_torso'), ('con_weapons', 'litr_pistols,litr_heavies'),
        ('con_apparel', 'litr_torso')]


def test_the_misc_and_junk_tabs_keep_fis_s_tag_groups_and_add_litrs_and_fis_s_valuables_after_them(tmp_path: Path) -> None:
    quest = TagGroup('litr_quest', 'Quest Items', 'Quest', ('Quest',))
    config = Config(frozenset({'Quest'}), frozenset(), {}, {}, (quest,), {'misc': ('litr_quest',), 'junk': ('valuables', 'litr_quest')})

    write(tmp_path, frozenset({'Quest'}), config)

    root = ElementTree.parse(tmp_path / TAG_GROUPS).getroot()
    assert [group.attrib['id'] for group in root.iter('taggroup')] == ['litr_quest']
    assert [(tab.attrib['id'], tab.attrib.get('taggroups'), tab.attrib['add-taggroups']) for tab in root.iter('tab')] == [
        ('pip_misc', None, 'litr_quest'), ('pip_junk', None, 'valuables,litr_quest'), ('con_misc_other', None, 'litr_quest'),
        ('con_junk', None, 'valuables,litr_quest')]


def test_a_litr_tag_group_no_kept_tab_adds_is_a_problem() -> None:
    quest = TagGroup('litr_quest', 'Quest Items', 'Quest', ('Quest',))
    config = Config(frozenset({'Quest'}), frozenset(), {}, {}, (quest,), {'misc': ('litr_qeust',)})

    assert problems(frozenset({'Quest'}), config) == ['litr_quest is in no tab']
