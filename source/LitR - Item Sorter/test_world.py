from pathlib import Path

import pytest
from medit import JsonRecord

from world import (
    AID,
    AMMUNITION,
    COMPONENT,
    JUNK,
    PLAYER_RACE,
    Merge,
    NameOverride,
    NameRule,
    Record,
    resolve,
    scripted_merges,
)

PISTOL, AUTOMATIC = '04A0A0:Fallout4.esm', '04A0A2:Fallout4.esm'


def name(text: str) -> dict[str, str]:
    return {'TargetLanguage': 'English', 'Value': text}


def weap(form_key: str, **body: object) -> Record:
    return Record(form_key, 'weap', form_key.partition(':')[0], {'FormKey': form_key, 'Name': name('Gun'), **body})


def omod(form_key: str, body: JsonRecord) -> Record:
    return Record(form_key, 'omod', form_key.partition(':')[0], body)


def test_a_weapon_spawns_with_the_keywords_its_default_template_adds_and_removes() -> None:
    receiver = omod('R:Mod.esp', {'Properties': [
        {'Property': 'Keywords', 'Record': AUTOMATIC, 'FunctionType': 'Add'},
        {'Property': 'Keywords', 'Record': PISTOL, 'FunctionType': 'Remove'}]})
    gun = weap('G:Mod.esp', Keywords=[PISTOL], ObjectTemplates=[{'Includes': []}, {'Default': True, 'Includes': [{'Mod': 'R:Mod.esp'}]}])

    assert resolve([gun, receiver]).items['G:Mod.esp'].keywords == {AUTOMATIC}


def test_a_mod_collection_in_the_template_adds_its_mods_keywords() -> None:
    collection = omod('C:Mod.esp', {'MajorRecordFlagsRaw': 0x80, 'Includes': [{'Mod': 'R:Mod.esp'}]})
    receiver = omod('R:Mod.esp', {'Properties': [{'Property': 'Keywords', 'Record': AUTOMATIC, 'FunctionType': 'Add'}]})
    gun = weap('G:Mod.esp', ObjectTemplates=[{'Default': True, 'Includes': [{'Mod': 'C:Mod.esp'}]}])

    assert resolve([gun, collection, receiver]).items['G:Mod.esp'].keywords == {AUTOMATIC}


def test_a_localized_name_reads_in_the_target_language() -> None:
    gun = weap('G:Fallout4.esm', Name={'TargetLanguage': 'English', 'Values': [
        {'Language': 'German', 'String': 'Pistole'}, {'Language': 'English', 'String': 'Pistol'}]})

    assert resolve([gun]).items['G:Fallout4.esm'].name == 'Pistol'


def test_unplayable_templated_and_unnamed_weapons_are_no_items() -> None:
    records = [
        weap('N:Mod.esp', Flags=['NotPlayable']), weap('T:Mod.esp', Template='G:Mod.esp'),
        Record('U:Mod.esp', 'weap', 'U', {'FormKey': 'U:Mod.esp'}), weap('G:Mod.esp')]

    assert set(resolve(records).items) == {'G:Mod.esp'}


def test_the_naming_rule_groups_are_those_a_weapon_or_armor_names() -> None:
    gun = weap('G:Mod.esp', InstanceNaming='I:Fallout4.esm')
    armor = Record('R:Mod.esp', 'armo', 'Armor', {'InstanceNaming': 'C:Fallout4.esm'})
    clothes = Record('C:Fallout4.esm', 'innr', 'dn_Clothes', {'RuleSets': []})
    group = Record('I:Fallout4.esm', 'innr', 'dn_CommonGun', {'RuleSets': [{'Names': [
        {'Name': name('Violent'), 'Keywords': ['V:Fallout4.esm'], 'Index': 1000}]}, {'Names': []}]})
    unnamed = Record('A:Fallout4.esm', 'innr', 'dn_CommonArmor', {'RuleSets': []})

    world = resolve([gun, group, armor, clothes, unnamed])

    assert (world.items['G:Mod.esp'].naming_group, set(world.naming_groups)) == ('I:Fallout4.esm', {'I:Fallout4.esm', 'C:Fallout4.esm'})
    assert world.unplaced == {'A:Fallout4.esm'}
    assert world.naming_groups['I:Fallout4.esm'].rule_sets == ((NameRule('Violent', frozenset({'V:Fallout4.esm'}), 1000),), ())


def test_a_leveled_lists_override_name_reaches_the_weapons_of_the_lists_it_holds() -> None:
    inner = Record('I:Mod.esp', 'lvli', 'Inner', {'Entries': [{'Data': {'Reference': 'G:Mod.esp'}}]})
    outer = Record('O:Mod.esp', 'lvli', 'Outer', {
        'Entries': [{'Data': {'Reference': 'I:Mod.esp'}}], 'OverrideName': name("Overseer's Guardian")})

    world = resolve([weap('G:Mod.esp'), inner, outer])

    assert world.name_overrides == {'O:Mod.esp': NameOverride('O:Mod.esp', 'OverrideName', "Overseer's Guardian", frozenset({'G:Mod.esp'}))}


def test_a_quest_alias_that_creates_a_weapon_names_it_by_its_display_name() -> None:
    message = Record('M:Fallout4.esm', 'mesg', 'MS16FahrenheitGunName', {'Name': name('Ashmaker')})
    quest = Record('Q:Fallout4.esm', 'qust', 'MS16', {'Aliases': [
        {'DisplayName': 'M:Fallout4.esm', 'CreateReferenceToObject': {'Object': 'G:Mod.esp'}},
        {'DisplayName': 'M:Fallout4.esm'}]})

    world = resolve([weap('G:Mod.esp'), message, quest])

    assert world.name_overrides['M:Fallout4.esm'] == NameOverride('M:Fallout4.esm', 'Name', 'Ashmaker', frozenset({'G:Mod.esp'}))


def test_a_group_a_quest_script_merges_into_a_named_group_is_its_source() -> None:
    merge = {'Members': [{'Name': 'RulesetDestination', 'Object': 'I:Fallout4.esm'}, {'Name': 'RulesetSource', 'Object': 'U:DLC.esm'}]}
    stray = {'Members': [{'Name': 'RulesetDestination', 'Object': 'I:Fallout4.esm'}, {'Name': 'RulesetSource', 'Object': 'L:Mod.esp'}]}
    quest = Record('Q:DLC.esm', 'qust', 'InstanceNamingRulesManager', {'VirtualMachineAdapter': {'Scripts': [
        {'Properties': [{'Name': 'InstanceNameRulesMergeData', 'Structs': [merge, stray]}]}]}})
    records = [
        weap('G:Mod.esp', InstanceNaming='I:Fallout4.esm'), quest, Record('L:Mod.esp', 'ligh', 'Light', {}),
        Record('I:Fallout4.esm', 'innr', 'dn_CommonGun', {'RuleSets': []}), Record('U:DLC.esm', 'innr', 'Update', {'RuleSets': []})]

    world = resolve(records)

    assert (world.naming_groups['I:Fallout4.esm'].sources, set(world.naming_groups)) == (
        frozenset({'U:DLC.esm'}), {'I:Fallout4.esm', 'U:DLC.esm'})


def test_a_merge_a_script_makes_places_its_source() -> None:
    records = [
        weap('G:Mod.esp', InstanceNaming='I:Fallout4.esm'), Record('I:Fallout4.esm', 'innr', 'dn_CommonGun', {'RuleSets': []}),
        Record('A:Mod.esp', 'innr', 'Atom', {'RuleSets': []})]

    world = resolve(records, [Merge('Atom', 'dn_CommonGun')])

    assert (world.naming_groups['I:Fallout4.esm'].sources, world.unplaced) == (frozenset({'A:Mod.esp'}), frozenset())


def test_a_merge_a_script_makes_between_groups_no_plugin_holds_fails_the_run() -> None:
    with pytest.raises(ValueError, match='NoSuchGroup'):
        resolve([Record('I:Fallout4.esm', 'innr', 'dn_CommonGun', {'RuleSets': []})], [Merge('NoSuchGroup', 'dn_CommonGun')])


def test_the_merges_scripts_make_are_read_with_their_reasons(tmp_path: Path) -> None:
    path = tmp_path / 'merges.toml'
    path.write_text('[[merge]]\nsource = "Atom"\ndestination = "dn_CommonArmor"\nreason = "Its script merges it."\n')

    assert scripted_merges(path) == (Merge('Atom', 'dn_CommonArmor'),)


def test_a_merge_with_no_reason_fails_the_read(tmp_path: Path) -> None:
    path = tmp_path / 'merges.toml'
    path.write_text('[[merge]]\nsource = "Atom"\ndestination = "dn_CommonArmor"\n')

    with pytest.raises(ValueError, match='reason'):
        scripted_merges(path)


def test_apparel_fills_its_slots_and_the_player_wears_it_when_one_of_its_armatures_fits_the_players_race() -> None:
    vest = Record('V:Mod.esp', 'armo', 'Vest', {
        'Name': name('Vest'), 'BipedBodyTemplate': {'FirstPersonFlags': ['TorsoArmor']}, 'Armatures': [{'ArmorAddon': 'H:Mod.esp'}]})
    cap = Record('K:Mod.esp', 'armo', 'KidsCap', {'Name': name('Cap'), 'Armatures': [{'ArmorAddon': 'C:Mod.esp'}]})
    skin = Record('S:Mod.esp', 'armo', 'Skin', {'Name': name('Skin'), 'MajorFlags': ['NonPlayable']})
    human = Record('H:Mod.esp', 'arma', 'VestAA', {'Race': 'G:Fallout4.esm', 'AdditionalRaces': [PLAYER_RACE]})
    child = Record('C:Mod.esp', 'arma', 'KidsCapAA', {'Race': 'K:Fallout4.esm'})

    items = resolve([vest, cap, skin, human, child]).items

    assert (set(items), items['V:Mod.esp'].slots, items['V:Mod.esp'].wearable, items['K:Mod.esp'].wearable) == (
        {'V:Mod.esp', 'K:Mod.esp'}, {'TorsoArmor'}, True, False)


def test_the_player_carries_aid_with_a_model_playable_ammo_junk_components_and_the_scrap_items_that_break_into_them() -> None:
    def record(form_key: str, record_type: str, **body: object) -> Record:
        return Record(form_key, record_type, form_key.partition(':')[0], {'Name': name(form_key), **body})

    world = resolve([
        record('Stimpak:Mod.esp', 'alch', Model={'File': 'Stimpak.nif'}, Flags=['Medicine']), record('Weary:Mod.esp', 'alch'),
        record('Round:Mod.esp', 'ammo'), record('Spray:Mod.esp', 'ammo', MajorFlags=['NonPlayable']),
        record('c_Steel:Mod.esp', 'cmpo', ScrapItem='Steel:Mod.esp'),
        record('Steel:Mod.esp', 'misc', Components=[{'Component': 'c_Steel:Mod.esp', 'Count': 1}]),
        record('Can:Mod.esp', 'misc', Components=[{'Component': 'c_Steel:Mod.esp', 'Count': 1}]), record('Key:Mod.esp', 'misc'),
        record('c_Asbestos:Mod.esp', 'cmpo', ScrapItem='LooseMod:Mod.esp'), record('LooseMod:Mod.esp', 'misc')])

    assert {key: item.kind for key, item in world.items.items()} == {
        'Stimpak:Mod.esp': AID, 'Round:Mod.esp': AMMUNITION, 'c_Steel:Mod.esp': COMPONENT, 'Steel:Mod.esp': COMPONENT, 'Can:Mod.esp': JUNK,
        'c_Asbestos:Mod.esp': COMPONENT}
    assert world.items['Stimpak:Mod.esp'].flags == {'Medicine'}


def test_a_leveled_lists_override_name_names_the_weapon_it_spawns_and_not_the_ammo_beside_it() -> None:
    unique = Record('L:Mod.esp', 'lvli', 'Unique', {
        'Entries': [{'Data': {'Reference': 'G:Mod.esp'}}, {'Data': {'Reference': 'A:Mod.esp'}}], 'OverrideName': name('The Striker')})
    ammo = Record('A:Mod.esp', 'ammo', 'Ammo', {'Name': name('Missile')})

    assert resolve([unique, weap('G:Mod.esp'), ammo]).name_overrides['L:Mod.esp'].items == {'G:Mod.esp'}
