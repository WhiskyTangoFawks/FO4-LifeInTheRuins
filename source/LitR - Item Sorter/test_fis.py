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
    config = Config(frozenset(), frozenset(), {}, {})

    assert problems(frozenset({'Heavy'}), config) == ['Heavy has no icon', 'Heavy is in no tag group']


def test_a_tag_fis_groups_needs_no_litr_tag_group() -> None:
    assert problems(frozenset({'Food'}), Config(frozenset({'Food'}), frozenset({'Food'}), {}, {})) == []


def test_the_add_ons_give_litrs_icons_and_set_the_weapon_and_apparel_tabs(tmp_path: Path) -> None:
    config = Config(frozenset({'Pistol', 'Torso'}), frozenset(), {'Heavy': Icon('M8r.WpnHeavy.Minigun', 'WeaponHeavy')}, {
        'weapons': (TagGroup('litr_pistols', 'Pistols', 'Pistol', ('Pistol',)), TagGroup('litr_heavies', 'Heavy', 'Heavy', ('Heavy',))),
        'apparel': (TagGroup('litr_torso', 'Torso', 'Torso', ('Torso',)),)})

    write(tmp_path, frozenset({'Pistol', 'Heavy', 'Torso'}), config)

    tags = ElementTree.parse(tmp_path / TAG_CONFIGURATION).getroot()
    groups = ElementTree.parse(tmp_path / TAG_GROUPS).getroot()
    assert [tag.attrib for tag in tags.iter('tag')] == [{'keyword': 'Heavy', 'icon': 'M8r.WpnHeavy.Minigun', 'colorname': 'WeaponHeavy'}]
    assert [(tab.attrib['id'], tab.attrib['taggroups']) for tab in groups.iter('tab')] == [
        ('pip_weapons', 'all,litr_pistols,litr_heavies'), ('pip_apparel', 'all,litr_torso'), ('con_weapons', 'litr_pistols,litr_heavies'),
        ('con_apparel', 'litr_torso')]
