from dataclasses import replace

from medit import NewRecord

from naming import NO_BASE_NAME, order
from patch import records, report
from tagging import ExceptionRule, tag
from test_tagging import KEYWORD_IDS, RULES
from world import PLAYER_RACE, Record, resolve

PISTOL, THROWN = KEYWORD_IDS['WeaponTypePistol'], KEYWORD_IDS['WeaponTypeThrown']


def name(text: str) -> dict[str, str]:
    return {'TargetLanguage': 'English', 'Value': text}


def test_the_patch_tags_and_orders_a_weapons_naming_rule_group_and_tags_the_name_of_one_named_once_and_each_unique_name() -> None:
    world = resolve([
        Record('P:Mod.esp', 'weap', 'Pistol10mm', {'FormKey': 'P:Mod.esp', 'Name': name('10mm'), 'Keywords': [PISTOL], 'InstanceNaming': 'I:Mod.esp'}),
        Record('G:Mod.esp', 'weap', 'Frag', {'FormKey': 'G:Mod.esp', 'Name': name('Frag Grenade'), 'Keywords': [THROWN]}),
        Record('I:Mod.esp', 'innr', 'dn_CommonGun', {'FormKey': 'I:Mod.esp', 'RuleSets': [
            {'Names': [{'Name': name('Violent'), 'Index': 1000}]}, {'Names': [{'Name': name('*'), 'Index': 10000}]}]}),
        Record('L:Mod.esp', 'lvli', 'Unique', {'FormKey': 'L:Mod.esp', 'Entries': [{'Data': {'Reference': 'P:Mod.esp'}}], 'OverrideName': name("Kellogg's Pistol")}),
        Record('M:Mod.esp', 'mesg', 'UniqueName', {'FormKey': 'M:Mod.esp', 'Name': name('Ashmaker')}),
        Record('Q:Mod.esp', 'qust', 'Quest', {'FormKey': 'Q:Mod.esp', 'Aliases': [{'DisplayName': 'M:Mod.esp', 'CreateReferenceToObject': {'Object': 'G:Mod.esp'}}]}),
    ])

    tagging = tag(world, RULES)
    written = {body['FormKey']: body for body in records(world, tagging, order(world.naming_groups, tagging.naming_rules, {})) if isinstance(body, dict)}

    assert set(written) == {'I:Mod.esp', 'G:Mod.esp', 'L:Mod.esp', 'M:Mod.esp'}
    assert {'Name': name('[Pistol]'), 'Keywords': [PISTOL], 'Index': 0} in written['I:Mod.esp']['RuleSets'][0]['Names']
    assert written['I:Mod.esp']['RuleSets'][1:] == [
        {'Names': [{'Name': name('*'), 'Index': 10000}]}, {'Names': [{'Name': name('| Violent'), 'Index': 1000}]}]
    assert (written['G:Mod.esp']['Name'], written['L:Mod.esp']['OverrideName'], written['M:Mod.esp']['Name']) == (
        name('[Grenade] Frag Grenade'), name("[Pistol] Kellogg's Pistol"), name('[Grenade] Ashmaker'))


def test_the_report_names_what_the_run_could_not_tag_order_or_place() -> None:
    world = resolve([
        Record('U:Mod.esp', 'weap', 'Paddle', {'FormKey': 'U:Mod.esp', 'Name': name('Paddle Ball'), 'InstanceNaming': 'I:Mod.esp'}),
        Record('I:Mod.esp', 'innr', 'dn_PowerArmor', {'FormKey': 'I:Mod.esp', 'RuleSets': [{'Names': [{'Name': name('Helmet'), 'Index': 0}]}]}),
        Record('B:Mod.esp', 'innr', 'dn_BACKUP', {'FormKey': 'B:Mod.esp', 'RuleSets': []}),
    ])
    tagging = tag(world, RULES)

    lines = report(world, tagging, order(world.naming_groups, tagging.naming_rules, {}))

    assert lines[lines.index('# Untagged') + 1:] == [
        'Paddle\tU:Mod.esp', '', '# Unordered', f'dn_PowerArmor\tI:Mod.esp\t{NO_BASE_NAME}', '', '# Unplaced', 'dn_BACKUP\tB:Mod.esp']


def test_the_patch_adds_the_tag_keyword_to_a_weapon_named_at_runtime_that_an_exception_tags_and_leads_its_group_with_the_rule() -> None:
    world = resolve([
        Record('U:Mod.esp', 'weap', 'Paddle', {'FormKey': 'U:Mod.esp', 'Name': name('Paddle Ball'), 'InstanceNaming': 'I:Mod.esp'}),
        Record('I:Mod.esp', 'innr', 'dn_CommonGun', {'FormKey': 'I:Mod.esp', 'RuleSets': [{'Names': [{'Name': name('*'), 'Index': 0}]}]}),
    ])
    tagging = tag(world, replace(RULES, exceptions=(ExceptionRule(('Paddle',), 'Other'),)))
    other = tagging.keywords['Other']

    written = {body['FormKey']: body for body in records(world, tagging, order(world.naming_groups, tagging.naming_rules, {})) if isinstance(body, dict)}

    assert (written['U:Mod.esp']['Keywords'], written['U:Mod.esp']['Name']) == ([other], name('Paddle Ball'))
    assert written['I:Mod.esp']['RuleSets'][0]['Names'][0] == {'Name': name('[Other]'), 'Keywords': [other], 'Index': 0}


def test_the_patch_adds_the_tag_keyword_to_apparel_named_at_runtime_and_drops_an_earlier_label_from_its_name() -> None:
    world = resolve([
        Record('V:Mod.esp', 'armo', 'Vest', {'FormKey': 'V:Mod.esp', 'Name': name('[Torso] Kevlar Vest'), 'Keywords': ['K:Mod.esp'],
                                              'BipedBodyTemplate': {'FirstPersonFlags': ['TorsoArmor']}, 'InstanceNaming': 'I:Mod.esp',
                                              'Armatures': [{'ArmorAddon': 'H:Mod.esp'}]}),
        Record('H:Mod.esp', 'arma', 'VestAA', {'FormKey': 'H:Mod.esp', 'Race': PLAYER_RACE}),
        Record('I:Mod.esp', 'innr', 'dn_CommonArmor', {'FormKey': 'I:Mod.esp', 'RuleSets': [{'Names': [{'Name': name('*'), 'Index': 0}]}]}),
    ])
    tagging = tag(world, RULES)

    made = records(world, tagging, order(world.naming_groups, tagging.naming_rules, {}))

    torso = tagging.keywords['Torso']
    written = {body['FormKey']: body for body in made if isinstance(body, dict)}
    keywords = {record.document['EditorID']: record.document['FormKey'] for record in made if isinstance(record, NewRecord)}
    assert (written['V:Mod.esp']['Name'], written['V:Mod.esp']['Keywords']) == (name('Kevlar Vest'), sorted(['K:Mod.esp', torso]))
    assert keywords['LitR_ItemSorter_Torso'] == torso
    assert {'Name': name('[Torso]'), 'Keywords': [torso], 'Index': 0} in written['I:Mod.esp']['RuleSets'][0]['Names']


def test_the_patch_tags_the_names_of_aid_junk_components_and_misc_items_and_numbers_perk_magazines() -> None:
    world = resolve([
        Record('S:Mod.esp', 'alch', 'Stimpak', {'FormKey': 'S:Mod.esp', 'Name': name('Stimpak'), 'Model': {'File': 'Stimpak.nif'},
                                                'Keywords': ['ST:Fallout4.esm']}),
        Record('C:Mod.esp', 'cmpo', 'c_Steel', {'FormKey': 'C:Mod.esp', 'Name': name('Steel'), 'ScrapItem': 'T:Mod.esp'}),
        Record('T:Mod.esp', 'misc', 'Steel', {'FormKey': 'T:Mod.esp', 'Name': name('Steel'), 'Components': [{'Component': 'C:Mod.esp', 'Count': 1}]}),
        Record('J:Mod.esp', 'misc', 'Can', {'FormKey': 'J:Mod.esp', 'Name': name('Tin Can'), 'Components': [{'Component': 'C:Mod.esp', 'Count': 1}]}),
        Record('M:Mod.esp', 'book', 'PerkMagGunsAndBullets08', {'FormKey': 'M:Mod.esp', 'Name': name('Guns and Bullets'), 'Keywords': ['PM:Fallout4.esm']}),
    ])

    tagging = tag(world, RULES)
    written = {body['FormKey']: body['Name'] for body in records(world, tagging, order(world.naming_groups, tagging.naming_rules, {})) if isinstance(body, dict)}

    assert written == {
        'S:Mod.esp': name('[Aid] Stimpak'), 'C:Mod.esp': name('[Resource] Steel'), 'T:Mod.esp': name('[Resource] Steel'),
        'J:Mod.esp': name('[Scrap] Tin Can'), 'M:Mod.esp': name('[PerkMag] Guns and Bullets #08')}
