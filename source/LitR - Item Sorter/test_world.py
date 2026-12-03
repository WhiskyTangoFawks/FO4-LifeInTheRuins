from medit import JsonRecord

from world import NameOverride, NameRule, Record, resolve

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


def test_the_naming_rule_groups_are_those_a_weapon_names() -> None:
    gun = weap('G:Mod.esp', InstanceNaming='I:Fallout4.esm')
    group = Record('I:Fallout4.esm', 'innr', 'dn_CommonGun', {'RuleSets': [{'Names': [
        {'Name': name('Violent'), 'Keywords': ['V:Fallout4.esm'], 'Index': 1000}]}, {'Names': []}]})
    unnamed = Record('A:Fallout4.esm', 'innr', 'dn_CommonArmor', {'RuleSets': []})

    world = resolve([gun, group, unnamed])

    assert (world.items['G:Mod.esp'].naming_group, set(world.naming_groups)) == ('I:Fallout4.esm', {'I:Fallout4.esm'})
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
