import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from tagging import (
    CLASSIFICATION,
    ExceptionRule,
    Rules,
    Tagging,
    TagRule,
    tag,
    tag_set,
    tagged,
)
from world import (
    AID,
    AMMUNITION,
    APPAREL,
    COMPONENT,
    HOLOTAPE,
    JUNK,
    KEY,
    KINDS,
    MISCELLANEOUS,
    WEAPON,
    WRITING,
    Item,
    NameOverride,
    NamingGroup,
    World,
)

GROUP = 'G:Fallout4.esm'
KEYWORD_IDS = {
    'WeaponTypeHeavyGun': 'A3:Fallout4.esm', 'WeaponTypeAutomatic': 'A2:Fallout4.esm', 'WeaponTypePistol': 'A0:Fallout4.esm',
    'WeaponTypeRifle': 'A1:Fallout4.esm', 'WeaponTypeMelee2H': 'A5:Fallout4.esm', 'WeaponTypeMelee1H': 'A4:Fallout4.esm',
    'WeaponTypeUnarmed': 'E:Fallout4.esm', 'WeaponTypeMine': 'M:Fallout4.esm', 'AnimsMine': 'AM:Fallout4.esm',
    'WeaponTypeThrown': 'T:Fallout4.esm', 'WeaponTypeExplosive': 'X:Fallout4.esm', 'WeaponTypeGrenade': 'N:Fallout4.esm',
    'ArmorTypePower': 'PA:Fallout4.esm', 'ObjectTypeAlcohol': 'AL:Fallout4.esm', 'ObjectTypeSyringerAmmo': 'SY:Fallout4.esm',
    'ChemTypeStealthBoy': 'SB:Fallout4.esm', 'ObjectTypeNukaCola': 'NC:Fallout4.esm', 'ObjectTypeDrink': 'DR:Fallout4.esm',
    'ObjectTypeWater': 'WA:Fallout4.esm', 'ObjectTypeStimpak': 'ST:Fallout4.esm', 'ObjectTypeFood': 'FO:Fallout4.esm',
    'CA_ObjType_ChemBad': 'CB:Fallout4.esm', 'ObjectTypeChem': 'CH:Fallout4.esm', 'isPowerArmorBattery': 'PB:Fallout4.esm',
    'PerkMagKeyword': 'PM:Fallout4.esm', 'ObjectTypeLooseMod': 'LM:Fallout4.esm', 'BobbleheadKeyword': 'BH:Fallout4.esm'}
TRANSFORM_IDS = {
    name: f'{name}:Fallout4.esm' for kind in KINDS for entry in tomllib.loads(CLASSIFICATION.read_text()).get(kind, [])
    for name in entry.get('transforms', [])}
RULES = replace(Rules.load(CLASSIFICATION, KEYWORD_IDS, TRANSFORM_IDS), exceptions=())


def weapon(form_key: str, *editor_ids: str, naming_group: str | None = GROUP) -> Item:
    return Item(form_key, WEAPON, form_key, form_key, frozenset(KEYWORD_IDS[editor_id] for editor_id in editor_ids), naming_group)


def run(*items: Item, overrides: tuple[NameOverride, ...] = (), rules: Rules = RULES) -> Tagging:
    world = World(
        {item.form_key: item for item in items}, {GROUP: NamingGroup(GROUP, 'dn_CommonGun', ())}, frozenset(),
        {override.form_key: override for override in overrides}, KEYWORD_IDS, {}, TRANSFORM_IDS)
    return tag(world, rules)


def excepting(*exceptions: ExceptionRule) -> Rules:
    return replace(RULES, exceptions=exceptions)


@pytest.mark.parametrize(('editor_ids', 'expected'), [
    (('WeaponTypePistol',), 'Pistol'),
    (('WeaponTypeRifle',), 'Rifle'),
    (('WeaponTypePistol', 'WeaponTypeAutomatic'), 'Automatic'),
    (('WeaponTypeRifle', 'WeaponTypeAutomatic'), 'Automatic'),
    (('WeaponTypeHeavyGun', 'WeaponTypeAutomatic'), 'Heavy'),
    (('WeaponTypeHeavyGun', 'WeaponTypeExplosive'), 'Heavy'),
    (('WeaponTypeMelee1H',), 'MeleeOneHand'),
    (('WeaponTypeMelee2H',), 'MeleeTwoHand'),
    (('WeaponTypeUnarmed',), 'Unarmed'),
    (('WeaponTypeThrown', 'WeaponTypeMine'), 'Mine'),
    (('AnimsMine', 'WeaponTypeThrown', 'WeaponTypeExplosive'), 'Mine'),
    (('WeaponTypeGrenade', 'WeaponTypeExplosive'), 'Grenade'),
    (('WeaponTypeExplosive',), 'Grenade'),
    (('WeaponTypeThrown',), 'Grenade'),
    (('WeaponTypeRifle', 'WeaponTypeExplosive'), 'Rifle'),
])
def test_a_weapon_takes_the_tag_of_the_perk_that_boosts_it(editor_ids: tuple[str, ...], expected: str) -> None:
    assert run(weapon('W:Mod.esp', *editor_ids)).items == {'W:Mod.esp': expected}


def test_a_receiver_that_makes_a_rifle_automatic_moves_its_tag() -> None:
    result = run(weapon('R:Mod.esp', 'WeaponTypeRifle'), weapon('A:Mod.esp', 'WeaponTypeRifle', 'WeaponTypeAutomatic'))

    assert result.items == {'R:Mod.esp': 'Rifle', 'A:Mod.esp': 'Automatic'}


def test_a_weapon_named_once_takes_its_tag_as_one_named_at_runtime_does() -> None:
    assert run(weapon('O:Mod.esp', 'WeaponTypeThrown', naming_group=None)).items == {'O:Mod.esp': 'Grenade'}


def test_a_weapon_no_rule_matches_is_untagged() -> None:
    result = run(weapon('W:Mod.esp'))

    assert (result.items, result.untagged) == ({}, frozenset({'W:Mod.esp'}))


def test_a_weapon_whose_naming_rule_group_the_world_lacks_is_untagged() -> None:
    result = run(weapon('W:Mod.esp', 'WeaponTypePistol', naming_group='Missing:Mod.esp'))

    assert (result.items, result.untagged) == ({}, frozenset({'W:Mod.esp'}))


def test_a_name_override_takes_the_tag_of_the_weapon_it_spawns() -> None:
    result = run(weapon('W:Mod.esp', 'WeaponTypeRifle'), overrides=(NameOverride('L:Mod.esp', 'Unique', 'OverrideName', 'Unique', frozenset({'W:Mod.esp'})),))

    assert result.name_overrides == {'L:Mod.esp': 'Rifle'}


def test_a_name_override_over_weapons_of_two_tags_is_untagged() -> None:
    result = run(
        weapon('P:Mod.esp', 'WeaponTypePistol'), weapon('R:Mod.esp', 'WeaponTypeRifle'),
        overrides=(NameOverride('L:Mod.esp', 'Unique', 'OverrideName', 'Unique', frozenset({'P:Mod.esp', 'R:Mod.esp'})),))

    assert ('L:Mod.esp' in result.untagged, result.name_overrides) == (True, {})


def test_tagged_replaces_an_earlier_tag() -> None:
    assert (tagged('Pistol', '10mm'), tagged('Pistol', '[10mm] 10mm')) == ('[Pistol] 10mm', '[Pistol] 10mm')


def test_tagged_keeps_a_name_that_is_only_a_label() -> None:
    assert tagged('Settings', '[Railroad Signal]') == '[Settings] [Railroad Signal]'


def test_a_rule_that_names_a_keyword_no_plugin_holds_fails_the_load(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('valuable_worth = 40\nperk_magazine = \"PerkMag\"\n\n[[weapon]]\ntag = "Pistol"\nkeywords = ["NoSuchKeyword"]\n')

    with pytest.raises(ValueError, match='NoSuchKeyword'):
        Rules.load(path, KEYWORD_IDS, TRANSFORM_IDS)


def test_a_rule_with_no_tag_fails_the_tag_set(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('[[weapon]]\nkeywords = ["WeaponTypePistol"]\n')

    with pytest.raises(ValueError, match='needs a tag'):
        tag_set(path)


def test_the_tag_set_is_every_tag_the_classification_gives() -> None:
    assert tag_set() == {rule.tag for rules in RULES.by_kind.values() for rule in rules} | {RULES.other_race}


def test_a_naming_rule_group_a_weapon_names_takes_the_weapon_tag_rules() -> None:
    assert run(weapon('W:Mod.esp', 'WeaponTypePistol')).naming_rules == {GROUP: RULES.by_kind[WEAPON]}


def armor(form_key: str, *slots: str, keywords: tuple[str, ...] = (), wearable: bool = True, naming_group: str | None = None) -> Item:
    return Item(form_key, APPAREL, form_key, form_key, frozenset(KEYWORD_IDS[editor_id] for editor_id in keywords), naming_group,
                slots=frozenset(slots), wearable=wearable)


@pytest.mark.parametrize(('slots', 'keywords', 'expected'), [
    (('Body', 'TorsoArmor', 'LeftArmArmor'), (), 'Clothes'),
    (('TorsoArmor', 'LeftArmArmor', 'RightArmArmor', 'LeftLegArmor', 'RightLegArmor'), (), 'Torso'),
    (('LeftArmArmor', 'RightArmArmor'), (), 'Arms'),
    (('RightArmArmor', 'RightHand'), (), 'ArmR'),
    (('LeftLegArmor',), (), 'LegL'),
    (('TorsoUnderArmor',), (), 'Clothes'),
    (('HairTop', 'Headband', 'Eyes'), (), 'Head'),
    (('Beard', 'Eyes', 'Headband', 'Mouth'), (), 'Face'),
    (('Headband',), (), 'Head'),
    (('Unnamed54',), (), 'Accessory'),
    (('HairTop', 'Eyes', 'Mouth'), ('ArmorTypePower',), 'PowerHelm'),
])
def test_apparel_takes_the_tag_of_its_outermost_or_largest_part(slots: tuple[str, ...], keywords: tuple[str, ...], expected: str) -> None:
    assert run(armor('A:Mod.esp', *slots, keywords=keywords)).items == {'A:Mod.esp': expected}


def test_apparel_the_player_cannot_wear_takes_the_other_race_tag() -> None:
    assert run(armor('K:Mod.esp', 'Body', wearable=False)).items == {'K:Mod.esp': RULES.other_race}


def test_a_naming_rule_group_apparel_names_takes_a_tag_rule_on_each_keyword_the_patch_adds() -> None:
    result = run(armor('A:Mod.esp', 'TorsoArmor', naming_group=GROUP))

    assert TagRule('Torso', frozenset({result.keywords['Torso']})) in result.naming_rules[GROUP]
    assert {rule.tag for rule in result.naming_rules[GROUP]} == result.keywords.keys() == {rule.tag for rule in RULES.by_kind[APPAREL]} | {RULES.other_race}
    assert len(set(result.keywords.values())) == len(result.keywords)
    assert all(keyword.endswith(':LitR - Item Sorter.esp') for keyword in result.keywords.values())


def test_a_rule_that_names_a_slot_the_game_lacks_fails_the_load(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('other_race = "NonHuman"\nvaluable_worth = 40\nperk_magazine = \"PerkMag\"\n\n[[apparel]]\ntag = "Torso"\nslots = ["TorsoAmor"]\n')

    with pytest.raises(ValueError, match='TorsoAmor'):
        Rules.load(path, KEYWORD_IDS, TRANSFORM_IDS)


def test_a_classification_with_no_tag_for_apparel_of_other_races_fails_the_tag_set(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('[[apparel]]\ntag = "Accessory"\n')

    with pytest.raises(ValueError, match='other_race'):
        tag_set(path)


def carried(
        kind: str, *keywords: str, flags: tuple[str, ...] = (), preview_transform: str | None = None, value: float = 0, weight: float = 0,
        editor_id: str = 'I', name: str = 'I') -> Item:
    return Item(
        'I:Mod.esp', kind, editor_id, name, frozenset(KEYWORD_IDS[keyword] for keyword in keywords), None, flags=frozenset(flags),
        preview_transform=TRANSFORM_IDS[preview_transform] if preview_transform else None, value=value, weight=weight)


@pytest.mark.parametrize(('keywords', 'flags', 'expected'), [
    (('ObjectTypeAlcohol', 'ObjectTypeNukaCola'), (), 'Liquor'),
    (('ObjectTypeSyringerAmmo',), (), 'SyringerDart'),
    (('ChemTypeStealthBoy',), ('Medicine',), 'StealthBoy'),
    (('ObjectTypeWater',), ('Medicine',), 'Drink'),
    (('ObjectTypeStimpak',), ('Medicine',), 'Aid'),
    ((), ('Medicine',), 'Aid'),
    (('ObjectTypeFood',), ('FoodItem',), 'Food'),
    (('ObjectTypeChem', 'CA_ObjType_ChemBad'), ('FoodItem',), 'Chem'),
    (('ObjectTypeChem',), (), 'Aid'),
])
def test_aid_takes_the_tag_of_the_first_rule_its_keywords_and_flags_match(keywords: tuple[str, ...], flags: tuple[str, ...], expected: str) -> None:
    assert run(carried(AID, *keywords, flags=flags)).items == {'I:Mod.esp': expected}


def test_aid_no_rule_matches_is_untagged() -> None:
    assert run(carried(AID, flags=('FoodItem',))).untagged == {'I:Mod.esp'}


@pytest.mark.parametrize(('item', 'expected'), [
    (carried(COMPONENT), 'Resource'),
    (carried(JUNK), 'Scrap'),
    (carried(AMMUNITION, 'isPowerArmorBattery'), 'FusionCore'),
    (carried(AMMUNITION), 'Ammo'),
])
def test_components_junk_and_ammo_take_their_kind_s_tags(item: Item, expected: str) -> None:
    assert run(item).items == {'I:Mod.esp': expected}


def test_a_rule_that_names_a_flag_its_kind_lacks_fails_the_load(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('other_race = "NonHuman"\nvaluable_worth = 40\nperk_magazine = \"PerkMag\"\n\n[[ammo]]\ntag = "Ammo"\nflags = ["Medicine"]\n')

    with pytest.raises(ValueError, match='Medicine'):
        Rules.load(path, KEYWORD_IDS, TRANSFORM_IDS)


@pytest.mark.parametrize(('item', 'expected'), [
    (carried(MISCELLANEOUS, 'ObjectTypeLooseMod', flags=('Quest',)), 'Mod'),
    (carried(MISCELLANEOUS, preview_transform='MiscMod01'), 'Mod'),
    (carried(MISCELLANEOUS, 'BobbleheadKeyword', flags=('Quest',), value=30, weight=0.25), 'PerkBobblehead'),
    (carried(MISCELLANEOUS, flags=('Quest',), preview_transform='MiscIDCard', value=250, weight=1), 'Quest'),
    (carried(MISCELLANEOUS, preview_transform='MiscIDCard'), 'Passcard'),
    (carried(MISCELLANEOUS, preview_transform='MiscModel', value=50, weight=1), 'Collectible'),
    (carried(MISCELLANEOUS, value=40, weight=1), 'Valuable'),
    (carried(MISCELLANEOUS, value=39, weight=1), 'Other'),
    (carried(MISCELLANEOUS, value=100), 'Other'),
    (carried(JUNK, flags=('Quest',), value=100, weight=1), 'Quest'),
    (carried(JUNK, value=12, weight=0.1), 'Valuable'),
    (carried(JUNK, value=3, weight=1), 'Scrap'),
    (carried(HOLOTAPE, preview_transform='MiscHolotapeGame', flags=('Program',)), 'Game'),
    (carried(HOLOTAPE, flags=('Terminal', 'Crafted')), 'Settings'),
    (carried(HOLOTAPE, flags=('Voice',)), 'HolotapeV'),
    (carried(HOLOTAPE, flags=('Terminal',)), 'HolotapeT'),
    (carried(KEY, preview_transform='UH_MiscHolotapeFlipped01'), 'Password'),
    (carried(KEY), 'Key'),
    (carried(WRITING, 'PerkMagKeyword', preview_transform='MiscNewspaper'), 'NotePubOcc'),
    (carried(WRITING, 'PerkMagKeyword'), 'PerkMag'),
    (carried(WRITING, preview_transform='MiscNewspaper'), 'NotePubOcc'),
    (carried(WRITING), 'Note'),
])
def test_misc_items_take_the_tag_of_the_first_rule_their_keywords_flags_worth_and_look_match(item: Item, expected: str) -> None:
    assert run(item).items == {'I:Mod.esp': expected}


@pytest.mark.parametrize(('item', 'expected'), [
    (carried(WRITING, 'PerkMagKeyword', editor_id='PerkMagGunsAndBullets08', name='Guns and Bullets'), {'I:Mod.esp': '08'}),
    (carried(WRITING, 'PerkMagKeyword', editor_id='DLC04_PerkMagScav03', name='SCAV! Issue #3'), {}),
    (carried(WRITING, editor_id='DN123_Note02', name='Note'), {}),
])
def test_a_perk_magazine_whose_name_holds_no_number_takes_its_issue_from_its_editor_id(item: Item, expected: dict[str, str]) -> None:
    assert run(item).issues == expected


def test_tagged_follows_the_name_with_its_issue_number() -> None:
    assert tagged('PerkMag', 'Guns and Bullets', '08') == '[PerkMag] Guns and Bullets #08'


def test_a_rule_that_names_a_preview_transform_no_plugin_holds_fails_the_load(tmp_path: Path) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text('other_race = "NonHuman"\nvaluable_worth = 40\nperk_magazine = \"PerkMag\"\n\n[[key]]\ntag = "Passcard"\ntransforms = ["MiscIDCrad"]\n')

    with pytest.raises(ValueError, match='MiscIDCrad'):
        Rules.load(path, KEYWORD_IDS, TRANSFORM_IDS)


def test_an_exception_tags_the_items_its_prefixes_begin_against_their_data() -> None:
    lemonade = carried(AID, 'ObjectTypeFood', flags=('FoodItem',), editor_id='MS17DeezerLemonade')

    assert run(lemonade, rules=excepting(ExceptionRule(('MS17Deezer',), 'Drink'))).items == {'I:Mod.esp': 'Drink'}


def test_an_exception_with_no_tag_leaves_its_items_neither_tagged_nor_untagged() -> None:
    holder = Item('H:Mod.esp', MISCELLANEOUS, 'WSFW_NameHolder_Settlement008', 'Replace Name', frozenset(), None)

    result = run(holder, rules=excepting(ExceptionRule(('WSFW_NameHolder_',), None)))

    assert (result.items, result.untagged) == ({}, frozenset())


@pytest.mark.parametrize(('exception_tag', 'expected'), [('Automatic', {'L:Mod.esp': 'Automatic'}), (None, {})])
def test_an_exception_tags_a_name_override_in_place_of_the_items_it_names(exception_tag: str | None, expected: dict[str, str]) -> None:
    result = run(
        weapon('P:Mod.esp', 'WeaponTypePistol'), weapon('R:Mod.esp', 'WeaponTypeRifle'),
        overrides=(NameOverride('L:Mod.esp', 'AX90Fury', 'OverrideName', 'AX90 Fury', frozenset({'P:Mod.esp', 'R:Mod.esp'})),),
        rules=excepting(ExceptionRule(('AX90Fury',), exception_tag)))

    assert ('L:Mod.esp' in result.untagged, result.name_overrides) == (False, expected)


def test_a_weapon_named_at_runtime_an_exception_tags_carries_a_keyword_its_group_s_first_tag_rule_matches() -> None:
    result = run(weapon('B:Mod.esp'), weapon('P:Mod.esp', 'WeaponTypePistol'), rules=excepting(ExceptionRule(('B:Mod.esp',), 'Other')))

    assert result.items == {'B:Mod.esp': 'Other', 'P:Mod.esp': 'Pistol'}
    assert result.item_keywords == {'B:Mod.esp': result.keywords['Other']}
    assert result.naming_rules[GROUP] == (TagRule('Other', frozenset({result.keywords['Other']})), *RULES.by_kind[WEAPON])


def test_an_exception_prefix_that_begins_no_editor_id_fails_the_run() -> None:
    with pytest.raises(ValueError, match='MS17Deezer'):
        run(weapon('W:Mod.esp', 'WeaponTypePistol'), rules=excepting(ExceptionRule(('MS17Deezer',), 'Drink')))


@pytest.mark.parametrize(('entry', 'message'), [
    ('prefixes = ["WSFW_NameHolder_"]', 'reason'),
    ('prefixes = ["MS17Deezer"]\ntag = "Lemonade"\nreason = "A drink."', 'Lemonade'),
])
def test_an_exception_with_no_reason_or_a_tag_no_rule_gives_fails_the_load(tmp_path: Path, entry: str, message: str) -> None:
    path = tmp_path / 'classification.toml'
    path.write_text(f'other_race = "NonHuman"\nvaluable_worth = 40\nperk_magazine = "PerkMag"\n\n[[exception]]\n{entry}\n')

    with pytest.raises(ValueError, match=message):
        Rules.load(path, KEYWORD_IDS, TRANSFORM_IDS)
