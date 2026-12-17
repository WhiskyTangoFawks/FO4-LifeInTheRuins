from pathlib import Path

import pytest
from medit import JsonRecord

from world import (
    AID,
    AMMUNITION,
    COMPONENT,
    HOLOTAPE,
    JUNK,
    KEY,
    MISCELLANEOUS,
    PLAYER_RACE,
    WRITING,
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

    assert world.name_overrides == {'O:Mod.esp': NameOverride('O:Mod.esp', 'Outer', 'OverrideName', "Overseer's Guardian", frozenset({'G:Mod.esp'}))}


def test_a_quest_alias_that_creates_a_weapon_names_it_by_its_display_name() -> None:
    message = Record('M:Fallout4.esm', 'mesg', 'MS16FahrenheitGunName', {'Name': name('Ashmaker')})
    quest = Record('Q:Fallout4.esm', 'qust', 'MS16', {'Aliases': [
        {'DisplayName': 'M:Fallout4.esm', 'CreateReferenceToObject': {'Object': 'G:Mod.esp'}},
        {'DisplayName': 'M:Fallout4.esm'}]})

    world = resolve([weap('G:Mod.esp'), message, quest])

    assert world.name_overrides['M:Fallout4.esm'] == NameOverride('M:Fallout4.esm', 'MS16FahrenheitGunName', 'Name', 'Ashmaker', frozenset({'G:Mod.esp'}))


def test_a_quest_alias_a_custom_item_script_forces_a_weapon_into_names_it_by_its_display_name_whichever_quest_holds_it() -> None:
    message = Record('M:Fallout4.esm', 'mesg', 'BoSMarshal_MaxsonFinalJudgment', {'Name': name('Final Judgment')})
    spawn = Record('L:Fallout4.esm', 'lvli', 'MaxsonsGatling', {'Entries': [{'Data': {'Reference': 'G:Mod.esp'}}]})
    item_data = {'Members': [
        {'Name': 'LeveledListToSpawnFrom', 'Object': 'L:Fallout4.esm'},
        {'Name': 'AliasToForceItemInto', 'Object': 'R:Fallout4.esm', 'Alias': 28}]}
    custom_items = Record('C:Fallout4.esm', 'qust', 'CustomItemQuest', {'VirtualMachineAdapter': {'Scripts': [
        {'Name': 'CustomItemQuestScript', 'Properties': [{'Name': 'ItemData', 'Structs': [item_data]}]}]}})
    reservations = Record('R:Fallout4.esm', 'qust', 'BoSReservations', {'Aliases': [{'ID': 28, 'DisplayName': 'M:Fallout4.esm'}]})

    world = resolve([weap('G:Mod.esp'), message, spawn, custom_items, reservations])

    assert world.name_overrides['M:Fallout4.esm'] == NameOverride(
        'M:Fallout4.esm', 'BoSMarshal_MaxsonFinalJudgment', 'Name', 'Final Judgment', frozenset({'G:Mod.esp'}))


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
        'c_Asbestos:Mod.esp': COMPONENT, 'Key:Mod.esp': MISCELLANEOUS, 'LooseMod:Mod.esp': MISCELLANEOUS}
    assert world.items['Stimpak:Mod.esp'].flags == {'Medicine'}


def test_a_leveled_lists_override_name_names_the_weapon_it_spawns_and_not_the_ammo_beside_it() -> None:
    unique = Record('L:Mod.esp', 'lvli', 'Unique', {
        'Entries': [{'Data': {'Reference': 'G:Mod.esp'}}, {'Data': {'Reference': 'A:Mod.esp'}}], 'OverrideName': name('The Striker')})
    ammo = Record('A:Mod.esp', 'ammo', 'Ammo', {'Name': name('Missile')})

    assert resolve([unique, weap('G:Mod.esp'), ammo]).name_overrides['L:Mod.esp'].items == {'G:Mod.esp'}


def carried(form_key: str, record_type: str, **body: object) -> Record:
    return Record(form_key, record_type, form_key.partition(':')[0], {'Name': name(form_key), **body})


def test_books_keys_and_holotapes_are_items_of_their_own_kinds_and_a_holotape_has_its_type() -> None:
    world = resolve([
        carried('Note:Mod.esp', 'book'), carried('Key:Mod.esp', 'keym'),
        carried('Tape:Mod.esp', 'note', Data={'MutagenObjectType': 'HolotapeVoice'})])

    assert {key: (item.kind, item.flags) for key, item in world.items.items()} == {
        'Note:Mod.esp': (WRITING, frozenset()), 'Key:Mod.esp': (KEY, frozenset()), 'Tape:Mod.esp': (HOLOTAPE, {'Voice'})}


def test_a_holotape_a_recipe_crafts_is_crafted_and_a_misc_item_a_recipe_crafts_is_no_quest_item() -> None:
    world = resolve([
        carried('Tape:Mod.esp', 'note', Data={'MutagenObjectType': 'HolotapeTerminal'}), carried('Box:Mod.esp', 'misc'),
        Record('T:Mod.esp', 'cobj', 'T_co', {'CreatedObject': 'Tape:Mod.esp'}), Record('B:Mod.esp', 'cobj', 'B_co', {'CreatedObject': 'Box:Mod.esp'})])

    assert (world.items['Tape:Mod.esp'].flags, world.items['Box:Mod.esp'].flags) == ({'Terminal', 'Crafted'}, frozenset())


def test_a_misc_or_junk_item_a_quest_object_alias_creates_or_forces_is_a_quest_item() -> None:
    quest = Record('Q:Mod.esp', 'qust', 'Quest', {'Aliases': [
        {'Flags': ['QuestObject'], 'CreateReferenceToObject': {'Object': 'Created:Mod.esp'}},
        {'Flags': ['QuestObject', 'Optional'], 'ForcedReference': 'Ref:Mod.esp'},
        {'Flags': ['Optional'], 'CreateReferenceToObject': {'Object': 'Loot:Mod.esp'}}]})
    world = resolve([
        quest, Record('Ref:Mod.esp', 'refr', '', {'Base': 'Forced:Mod.esp'}), carried('Created:Mod.esp', 'misc'),
        carried('Forced:Mod.esp', 'misc', Components=[{'Component': 'c_Steel:Mod.esp', 'Count': 1}]), carried('Loot:Mod.esp', 'misc')])

    assert {key: item.flags for key, item in world.items.items()} == {
        'Created:Mod.esp': {'Quest'}, 'Forced:Mod.esp': {'Quest'}, 'Loot:Mod.esp': frozenset()}


def test_a_misc_item_has_its_preview_transform_value_and_weight() -> None:
    item = resolve([carried('Watch:Mod.esp', 'misc', PreviewTransform='W:Fallout4.esm', Value=100, Weight=0.5)]).items['Watch:Mod.esp']

    assert (item.preview_transform, item.value, item.weight) == ('W:Fallout4.esm', 100, 0.5)
