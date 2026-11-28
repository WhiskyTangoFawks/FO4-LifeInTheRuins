import medit
import pytest

from config import Config, Faction
from patcher import Built, Record, UnresolvedNames, build

CHANCE_ALWAYS = 2.3283064370807974e-08
VAULT81 = '0581B3:Fallout4.esm'
PAINT = '000861:Paints.esp'


class FakeWorld:
    def __init__(self, *records: Record) -> None:
        self.records = {record.form_key: record for record in records}

    def resolve(self, name: str) -> str | None:
        return name if name in self.records else next((key for key, record in self.records.items() if record.editor_id == name), None)

    def record(self, form_key: str) -> Record | None:
        return self.records.get(form_key)

    def of_type(self, record_type: str) -> list[Record]:
        return [record for record in self.records.values() if record.record_type == record_type]

    def load_order(self) -> list[str]:
        return list(dict.fromkeys(form_key.split(':', 1)[1] for form_key in self.records))


def record(form_key: str, editor_id: str, record_type: str) -> Record:
    return Record(form_key, editor_id, record_type, {'FormKey': form_key, 'EditorID': editor_id})


def vault_tec(
        name: str = 'VaultTec', game_factions: tuple[str, ...] = ('CrimeVault81',), name_patterns: tuple[str, ...] = (),
        paintjobs: tuple[str, ...] = ('Paint',), keyword: str | None = None) -> Faction:
    return Faction(name, game_factions, name_patterns, paintjobs, keyword)


def test_the_build_fails_listing_every_name_the_load_order_lacks() -> None:
    world = FakeWorld(record(VAULT81, 'CrimeVault81', 'fact'))
    faction = vault_tec(game_factions=('CrimeVault81', 'NoSuchFaction'), paintjobs=('Paint', 'NoSuchPaint'), keyword='NoSuchKeyword')
    config = Config((faction,))

    with pytest.raises(UnresolvedNames) as refused:
        build(config, world)

    assert refused.value.names == ['NoSuchFaction', 'Paint', 'NoSuchPaint', 'NoSuchKeyword']


def test_a_name_that_names_the_wrong_kind_of_record_is_unresolved() -> None:
    world = FakeWorld(record(VAULT81, 'CrimeVault81', 'fact'), record(PAINT, 'Paint', 'kywd'))

    with pytest.raises(UnresolvedNames) as refused:
        build(Config((vault_tec(),)), world)

    assert refused.value.names == ['Paint']


AP = '024004:Fallout4.esm'
MATERIAL = '0008D7:Paints.esp'
SHARED = '023329:Fallout4.esm'
WEAPON = '043225:Fallout4.esm'
NPC = '02A825:Fallout4.esm'
OUTFIT = '1103A5:Fallout4.esm'
FACTIONS_FLAG = 0x4
INVENTORY_FLAG = 0x100


def paintjob(form_key: str, editor_id: str, attach_point: str = AP, keywords: tuple[str, ...] = (MATERIAL,)) -> Record:
    return Record(form_key, editor_id, 'omod', {
        'FormKey': form_key, 'EditorID': editor_id, 'AttachPoint': attach_point, 'TargetOmodKeywords': list(keywords)})


def weapon(form_key: str, editor_id: str, templates: list[medit.JsonRecord] | None = None) -> Record:
    default: medit.JsonRecord = {'Default': True, 'Includes': [{'Mod': '09983D:Fallout4.esm', 'DontUseAll': True}]}
    return Record(form_key, editor_id, 'weap', {
        'FormKey': form_key, 'EditorID': editor_id, 'AttachParentSlots': [AP], 'Keywords': [MATERIAL, '1C9E78:Fallout4.esm'],
        'ObjectTemplates': [default] if templates is None else templates})


def leveled_list(form_key: str, editor_id: str, *references: str) -> Record:
    return Record(form_key, editor_id, 'lvli', {
        'FormKey': form_key, 'EditorID': editor_id, 'Flags': ['CalculateForEachItemInCount'],
        'Entries': [{'Data': {'Level': 1, 'Reference': reference, 'Count': 1}} for reference in references]})


def npc(
        form_key: str, editor_id: str, *items: str, factions: tuple[str, ...] = (), outfit: str | None = None,
        flags: int | str | None = None, links: dict[str, str] | None = None, default_template: str | None = None) -> Record:
    document: medit.JsonRecord = {
        'FormKey': form_key, 'EditorID': editor_id, 'Items': [{'Item': {'Item': item, 'Count': 1}} for item in items]}
    if factions:
        document['Factions'] = [{'Faction': faction} for faction in factions]
    if outfit is not None:
        document['DefaultOutfit'] = outfit
    if flags is not None:
        document['UseTemplateActors'] = str(flags)
    if links is not None:
        document['TemplateActors'] = links
    if default_template is not None:
        document['DefaultTemplate'] = default_template
    return Record(form_key, editor_id, 'npc_', document)


def outfit(form_key: str, editor_id: str, *items: str) -> Record:
    return Record(form_key, editor_id, 'otft', {'FormKey': form_key, 'EditorID': editor_id, 'Items': list(items)})


def documents(built: Built) -> dict[str, medit.JsonRecord]:
    made = [made_record.document if isinstance(made_record, medit.NewRecord) else made_record for made_record in built.records]
    return {document['EditorID']: document for document in made}


def vault_world(*more: Record) -> FakeWorld:
    return FakeWorld(
        record(VAULT81, 'CrimeVault81', 'fact'), record(AP, 'ap_gun_Material', 'kywd'), paintjob(PAINT, 'Paint'),
        weapon(WEAPON, 'Pistol'),
        leveled_list(SHARED, 'LLI_Weapons_Citizen', WEAPON),
        npc(NPC, 'V81_Priscilla', SHARED, factions=(VAULT81,)), *more)


def test_a_member_draws_from_a_list_of_the_factions_around_the_shared_list() -> None:
    made = documents(build(Config((vault_tec(),)), vault_world()))

    keyword = made['if_tmp_VaultTec']['FormKey']
    wrapper = made['LLI_Weapons_Citizen_VaultTec']
    assert wrapper['Entries'] == [{'Data': {'Level': 1, 'Reference': SHARED, 'Count': 1}}]
    assert wrapper['FilterKeywordChances'] == [{'FilterKeyword': keyword, 'Chance': CHANCE_ALWAYS}]
    assert made['V81_Priscilla']['Items'] == [{'Item': {'Item': wrapper['FormKey'], 'Count': 1}}]
    assert 'LLI_Weapons_Citizen' not in made


def test_an_npc_of_no_listed_faction_keeps_the_shared_list() -> None:
    other = npc('1AC87B:Fallout4.esm', 'Stranger', SHARED, factions=('0581B4:Fallout4.esm',))
    made = documents(build(Config((vault_tec(),)), vault_world(other, npc('1AC87C:Fallout4.esm', 'Nobody', SHARED))))

    assert 'Stranger' not in made
    assert 'Nobody' not in made


def test_a_name_pattern_finds_npcs_only_where_the_data_gives_them_no_faction() -> None:
    unaffiliated = npc('0CB1DA:Fallout4.esm', 'MQ101VaultTecSecurity01', SHARED)
    affiliated = npc('0CB1DB:Fallout4.esm', 'MQ101VaultTecSecurity02', SHARED, factions=('0581B4:Fallout4.esm',))
    made = documents(build(Config((vault_tec(name_patterns=('^MQ101VaultTec',)),)), vault_world(unaffiliated, affiliated)))

    assert 'MQ101VaultTecSecurity01' in made
    assert 'MQ101VaultTecSecurity02' not in made


def test_one_list_of_the_faction_serves_all_its_npcs() -> None:
    sibling = npc('02A826:Fallout4.esm', 'V81_Sibling', SHARED, factions=(VAULT81,))
    made = documents(build(Config((vault_tec(),)), vault_world(sibling)))

    assert made['V81_Sibling']['Items'] == made['V81_Priscilla']['Items']


def test_an_entry_that_reaches_no_item_the_faction_takes_is_left() -> None:
    plain = leveled_list('0CF798:Fallout4.esm', 'LLE_Pockets', '0B0B0B:Fallout4.esm')
    keys = npc('02A827:Fallout4.esm', 'V81_Keeper', '0B0B0B:Fallout4.esm', '0C0C0C:Fallout4.esm', factions=(VAULT81,))
    made = documents(build(Config((vault_tec(),)), vault_world(plain, keys)))

    assert 'V81_Keeper' not in made


def test_a_list_is_found_through_the_lists_it_holds() -> None:
    outer = leveled_list('0CF798:Fallout4.esm', 'LLI_Outer', SHARED)
    holder = npc('02A827:Fallout4.esm', 'V81_Keeper', outer.form_key, factions=(VAULT81,))
    made = documents(build(Config((vault_tec(),)), vault_world(outer, holder)))

    assert made['LLI_Outer_VaultTec']['Entries'][0]['Data']['Reference'] == outer.form_key


def test_an_item_the_faction_takes_gets_a_template_of_the_faction_beside_each_template_that_stands_alone() -> None:
    standing = {'Keywords': ['160404:Fallout4.esm'], 'Includes': [{'Mod': '1879DD:Fallout4.esm', 'DontUseAll': True}]}
    epic = {'AddonIndex': 1, 'Keywords': ['05F42D:Fallout4.esm']}
    default = {'Default': True}
    pistol = weapon(WEAPON, 'Pistol', [default, standing, epic])
    made = documents(build(Config((vault_tec(),)), vault_world(pistol)))

    keyword = made['if_tmp_VaultTec']['FormKey']
    modcol = next(doc for name, doc in made.items() if name.startswith('modcol_VaultTec_ap_gun_Material_'))
    assert made['Pistol']['ObjectTemplates'] == [default, standing, epic] + [
        {'AddonIndex': 0, 'Keywords': [keyword], 'Includes': [{'Mod': modcol['FormKey'], 'DontUseAll': True}]},
        {'AddonIndex': 1, 'Keywords': [keyword], 'Includes': [{'Mod': modcol['FormKey'], 'DontUseAll': True}]}]
    assert modcol['AttachPoint'] == AP
    assert modcol['Includes'] == [{'Mod': PAINT, 'DoNotUseAll': True}]
    assert modcol['MajorRecordFlagsRaw'] == 0x80


def test_an_item_gets_the_template_once_however_many_npcs_draw_it() -> None:
    sibling = npc('02A826:Fallout4.esm', 'V81_Sibling', WEAPON, factions=(VAULT81,))
    made = documents(build(Config((vault_tec(),)), vault_world(sibling)))

    [_, faction_template] = made['Pistol']['ObjectTemplates']
    assert len(faction_template['Includes']) == 1


def test_a_paintjob_that_two_factions_list_goes_to_neither() -> None:
    config = Config((vault_tec(), vault_tec(name='Doctors', game_factions=('CrimeVault81',))))
    built = build(config, vault_world())

    assert built.records == []
    assert any('Paint' in warning and 'VaultTec' in warning and 'Doctors' in warning for warning in built.warnings)


def test_an_npc_of_two_factions_belongs_to_neither() -> None:
    other = record('0581B4:Fallout4.esm', 'SettlementVault81', 'fact')
    second = paintjob('000862:Paints.esp', 'Second')
    config = Config((vault_tec(), vault_tec(name='Settlers', game_factions=('SettlementVault81',), paintjobs=('Second',))))
    built = build(config, vault_world(other, second, npc('02A826:Fallout4.esm', 'V81_Both', SHARED, factions=(VAULT81, other.form_key))))

    assert 'V81_Both' not in documents(built)
    assert any('V81_Both' in warning for warning in built.warnings)


def test_the_warnings_name_each_paintjob_no_item_takes_and_each_faction_none_of_whose_paintjobs_fit() -> None:
    stray = paintjob('000863:Paints.esp', 'Stray', keywords=('0C0C0C:Paints.esp',))
    stray_too = paintjob('000864:Paints.esp', 'Stray2', keywords=('0C0C0C:Paints.esp',))
    config = Config((vault_tec(paintjobs=('Paint', 'Stray')), vault_tec(name='Doctors', game_factions=(), paintjobs=('Stray2',))))
    built = build(config, vault_world(stray, stray_too))

    assert built.warnings == [
        'VaultTec: no item takes Stray.', 'Doctors: no item takes Stray2.', 'Doctors: no item takes any of its paintjobs.']


def test_an_item_with_no_templates_cannot_take_a_template_and_is_passed_over() -> None:
    bare = weapon(WEAPON, 'Pistol')
    del bare.document['ObjectTemplates']
    built = build(Config((vault_tec(),)), FakeWorld(*vault_world().records.values(), bare))

    assert built.records == []
    assert built.warnings == ['VaultTec: no item takes Paint.', 'VaultTec: no item takes any of its paintjobs.']


def test_a_record_keeps_its_formkey_when_the_load_order_around_it_changes() -> None:
    other = leveled_list('0CF798:Fallout4.esm', 'LLI_Other', WEAPON)
    newcomer = npc('02A826:Fallout4.esm', 'V81_Newcomer', other.form_key, factions=(VAULT81,))
    before = documents(build(Config((vault_tec(),)), vault_world()))
    after = documents(build(Config((vault_tec(),)), vault_world(other, newcomer)))

    for name in ('if_tmp_VaultTec', 'LLI_Weapons_Citizen_VaultTec'):
        assert after[name]['FormKey'] == before[name]['FormKey']
    assert before['if_tmp_VaultTec']['FormKey'] == 'ADE156:Faction Paintjobs.esp'


EXISTING = '0CF78F:Fallout4.esm'
OTHER_POINT = '1E32C8:Fallout4.esm'


def keyed_world(included_point: str) -> tuple[FakeWorld, medit.JsonRecord]:
    owned = paintjob('000870:Paints.esp', 'Owned', attach_point=included_point)
    keyed: medit.JsonRecord = {'Keywords': [EXISTING], 'Includes': [{'Mod': owned.form_key, 'DontUseAll': True}]}
    default: medit.JsonRecord = {'Default': True}
    return vault_world(record(EXISTING, 'if_tmp_Existing', 'kywd'), owned, weapon(WEAPON, 'Pistol', [default, keyed])), keyed


def test_a_faction_that_already_distributes_on_an_item_gets_its_paintjobs_added_not_a_second_template() -> None:
    world, keyed = keyed_world(OTHER_POINT)
    made = documents(build(Config((vault_tec(keyword='if_tmp_Existing'),)), world))

    modcol = next(doc for name, doc in made.items() if name.startswith('modcol_VaultTec_'))
    assert made['Pistol']['ObjectTemplates'] == [
        {'Default': True}, {**keyed, 'Includes': [*keyed['Includes'], {'Mod': modcol['FormKey'], 'DontUseAll': True}]}]
    assert 'if_tmp_VaultTec' not in made


def test_an_item_whose_template_of_the_faction_already_covers_the_attach_point_is_left() -> None:
    world, _ = keyed_world(AP)
    made = documents(build(Config((vault_tec(keyword='if_tmp_Existing'),)), world))

    assert 'Pistol' not in made


def test_two_editor_ids_that_hash_to_one_formkey_fail_the_build() -> None:
    first, second = 'Faction4086', 'Faction7593'
    config = Config((vault_tec(name=first), vault_tec(name=second, game_factions=('SettlementVault81',), paintjobs=('Second',))))
    settlement = record('0581B4:Fallout4.esm', 'SettlementVault81', 'fact')
    settler = npc('02A826:Fallout4.esm', 'V81_Settler', SHARED, factions=(settlement.form_key,))
    world = vault_world(paintjob('000862:Paints.esp', 'Second'), settlement, settler)

    with pytest.raises(ValueError, match='share the FormKey'):
        build(config, world)


def test_a_made_record_leads_with_the_type_that_mutagen_reads_first() -> None:
    made = documents(build(Config((vault_tec(),)), vault_world()))

    modcol = next(doc for name, doc in made.items() if name.startswith('modcol_'))
    assert next(iter(modcol)) == 'MutagenObjectType'


def test_a_paintjob_a_faction_names_twice_is_not_contested() -> None:
    config = Config((vault_tec(paintjobs=('Paint', PAINT)),))
    built = build(config, vault_world())

    assert built.warnings == []
    assert 'Pistol' in documents(built)


def test_a_list_that_already_carries_the_factions_keyword_is_not_wrapped_again() -> None:
    carrying = leveled_list(SHARED, 'LLI_Weapons_Citizen', WEAPON)
    carrying.document['FilterKeywordChances'] = [{'FilterKeyword': EXISTING, 'Chance': CHANCE_ALWAYS}]
    world, _ = keyed_world(OTHER_POINT)
    made = documents(build(Config((vault_tec(keyword='if_tmp_Existing'),)), FakeWorld(*world.records.values(), carrying)))

    assert 'V81_Priscilla' not in made
    assert 'Pistol' in made


def test_a_paintjob_with_no_editor_id_is_named_by_its_formkey_in_a_warning() -> None:
    nameless = Record(
        '000865:Paints.esp', None, 'omod', {'FormKey': '000865:Paints.esp', 'AttachPoint': AP, 'TargetOmodKeywords': ['0C0C0C:Paints.esp']})
    built = build(Config((vault_tec(paintjobs=('000865:Paints.esp',)),)), vault_world(nameless))

    assert built.warnings[0] == 'VaultTec: no item takes 000865:Paints.esp.'


def test_a_member_dresses_from_an_outfit_of_the_faction_whose_lists_that_reach_a_fitting_item_are_wrapped() -> None:
    dress = outfit(OUTFIT, 'Vault81Outfit', SHARED, '0B0B0B:Fallout4.esm')
    member = npc('02A826:Fallout4.esm', 'V81_Dressed', factions=(VAULT81,), outfit=OUTFIT)
    made = documents(build(Config((vault_tec(),)), vault_world(dress, member)))

    assert made['Vault81Outfit_VaultTec']['Items'] == [made['LLI_Weapons_Citizen_VaultTec']['FormKey'], '0B0B0B:Fallout4.esm']
    assert made['V81_Dressed']['DefaultOutfit'] == made['Vault81Outfit_VaultTec']['FormKey']
    assert 'Vault81Outfit' not in made


def test_an_outfit_that_reaches_no_fitting_item_is_left() -> None:
    dress = outfit(OUTFIT, 'Vault81Outfit', '0B0B0B:Fallout4.esm')
    member = npc('02A826:Fallout4.esm', 'V81_Dressed', factions=(VAULT81,), outfit=OUTFIT)
    made = documents(build(Config((vault_tec(),)), vault_world(dress, member)))

    assert 'V81_Dressed' not in made
    assert 'Vault81Outfit_VaultTec' not in made


def test_members_in_one_outfit_share_the_outfit_of_the_faction() -> None:
    dress = outfit(OUTFIT, 'Vault81Outfit', SHARED)
    first = npc('02A826:Fallout4.esm', 'V81_First', factions=(VAULT81,), outfit=OUTFIT)
    second = npc('02A827:Fallout4.esm', 'V81_Second', factions=(VAULT81,), outfit=OUTFIT)
    made = documents(build(Config((vault_tec(),)), vault_world(dress, first, second)))

    assert made['V81_First']['DefaultOutfit'] == made['V81_Second']['DefaultOutfit']


TEMPLATE = '216241:Fallout4.esm'


def test_an_npc_that_takes_its_factions_from_a_template_belongs_to_the_templates_factions() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', factions=(VAULT81,))
    heir = npc('02A826:Fallout4.esm', 'V81_Heir', SHARED, flags=FACTIONS_FLAG, links={'FactionsTemplate': TEMPLATE})
    made = documents(build(Config((vault_tec(),)), vault_world(template, heir)))

    assert 'V81_Heir' in made


def test_a_template_link_whose_flag_is_off_gives_nothing() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', factions=(VAULT81,))
    other = record('0581B4:Fallout4.esm', 'SettlementVault81', 'fact')
    heir = npc('02A826:Fallout4.esm', 'V81_Heir', SHARED, factions=(other.form_key,), flags=0, links={'FactionsTemplate': TEMPLATE})
    made = documents(build(Config((vault_tec(),)), vault_world(template, other, heir)))

    assert 'V81_Heir' not in made


def test_a_flag_that_is_on_with_no_link_takes_the_default_template() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', factions=(VAULT81,))
    heir = npc('02A826:Fallout4.esm', 'V81_Heir', SHARED, flags=FACTIONS_FLAG, default_template=TEMPLATE)
    made = documents(build(Config((vault_tec(),)), vault_world(template, heir)))

    assert 'V81_Heir' in made


def test_an_npc_that_takes_its_inventory_from_a_template_leaves_the_wrapping_to_the_template() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', SHARED, factions=(VAULT81,))
    heir = npc(
        '02A826:Fallout4.esm', 'V81_Heir', SHARED, factions=(VAULT81,), flags=INVENTORY_FLAG, links={'InventoryTemplate': TEMPLATE})
    made = documents(build(Config((vault_tec(),)), vault_world(template, heir)))

    assert 'V81CitizenTemplate' in made
    assert 'V81_Heir' not in made


def test_an_npc_that_takes_its_inventory_from_a_template_outside_the_faction_is_left_and_warned_of() -> None:
    template = npc(TEMPLATE, 'SharedTemplate', SHARED)
    heir = npc(
        '02A826:Fallout4.esm', 'V81_Heir', SHARED, factions=(VAULT81,), flags=INVENTORY_FLAG, links={'InventoryTemplate': TEMPLATE})
    built = build(Config((vault_tec(),)), vault_world(template, heir))

    assert 'V81_Heir' not in documents(built)
    assert 'SharedTemplate' not in documents(built)
    assert any('V81_Heir' in warning and 'SharedTemplate' in warning for warning in built.warnings)


def test_flags_the_index_spells_as_names_are_read_by_name() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', factions=(VAULT81,))
    heir = npc('02A826:Fallout4.esm', 'V81_Heir', SHARED, flags='Stats, Factions', links={'FactionsTemplate': TEMPLATE})
    made = documents(build(Config((vault_tec(),)), vault_world(template, heir)))

    assert 'V81_Heir' in made


def test_an_npc_whose_template_holds_nothing_the_faction_takes_is_not_warned_of() -> None:
    template = npc(TEMPLATE, 'CatTemplate', '0B0B0B:Fallout4.esm')
    heir = npc('02A826:Fallout4.esm', 'V81_Cat', factions=(VAULT81,), flags=INVENTORY_FLAG, links={'InventoryTemplate': TEMPLATE})
    built = build(Config((vault_tec(),)), vault_world(template, heir))

    assert built.warnings == []


def test_a_template_that_an_npc_outside_the_faction_takes_its_inventory_from_is_left_and_warned_of() -> None:
    template = npc(TEMPLATE, 'V81CitizenTemplate', SHARED, factions=(VAULT81,))
    stranger = npc('02A826:Fallout4.esm', 'Stranger', flags=INVENTORY_FLAG, links={'InventoryTemplate': TEMPLATE})
    built = build(Config((vault_tec(),)), vault_world(template, stranger))

    assert 'V81CitizenTemplate' not in documents(built)
    assert any('V81CitizenTemplate' in warning and 'Stranger' in warning for warning in built.warnings)


RECEIVER = 'Weapons\\CombatShotgun\\TGunReceiver.BGSM'
GRIP = 'Weapons\\CombatShotgun\\TGunGrip1.BGSM'
BARREL = 'Weapons\\CombatShotgun\\TGunBarrel.BGSM'
# Each material's entry as Fallout4.esm's submachine gun models hold it.
MODEL_ENTRIES = {RECEIVER: '257EF8826267736D19A63CCC', GRIP: 'F4E00C286267736D19A63CCC', BARREL: 'D7F73AD36267736D19A63CCC'}
MODEL_HEADER = '0400000000000000000000000000000000000000'
# As Mutagen writes it: a comparison value of 0 is left out.
NEVER = {
    'MutagenObjectType': 'ConditionFloat', 'CompareOperator': 'LessThan',
    'Data': {'MutagenObjectType': 'FunctionConditionData', 'Function': 'GetRandomPercent'}}
GUN = '0C1A6D:Fallout4.esm'
EARLY = '000801:Early.esp'
LATE = '000802:Late.esp'


def model(*materials: str) -> medit.JsonRecord:
    return {'File': 'Weapons\\SMG\\SMG.nif', 'Data': '0x' + MODEL_HEADER + ''.join(MODEL_ENTRIES[material] for material in materials)}


def swap(form_key: str, *substitutions: tuple[str, str]) -> Record:
    return Record(form_key, None, 'mswp', {'FormKey': form_key, 'Substitutions': [
        {'OriginalMaterial': original, 'ReplacementMaterial': replacement} for original, replacement in substitutions]})


def finish(form_key: str, editor_id: str, swap_key: str, *properties: medit.JsonRecord, attach_point: str = AP) -> Record:
    painted = paintjob(form_key, editor_id, attach_point)
    painted.document['Properties'] = [{'Property': 'MaterialSwaps', 'Record': swap_key}, *properties]
    return painted


def recipe(form_key: str, made: str) -> Record:
    return Record(form_key, None, 'cobj', {'FormKey': form_key, 'CreatedObject': made, 'Components': []})


def gun(form_key: str = GUN, editor_id: str = 'SMG', *materials: str) -> Record:
    item = weapon(form_key, editor_id)
    item.document['Model'] = model(*(materials or (RECEIVER, GRIP)))
    return item


def finish_world(*more: Record) -> FakeWorld:
    return FakeWorld(record(AP, 'ap_gun_Material', 'kywd'), gun(), *more)


def by_form_key(built: Built) -> dict[str, medit.JsonRecord]:
    made = [made_record.document if isinstance(made_record, medit.NewRecord) else made_record for made_record in built.records]
    return {document['FormKey']: document for document in made}


def test_of_two_paintjobs_that_look_the_same_on_an_item_one_stays_and_the_others_recipes_are_switched_off() -> None:
    black = swap('000810:Early.esp', (RECEIVER, 'black\\receiver.bgsm'))
    late_recipes = recipe('000821:Late.esp', LATE), recipe('000822:Late.esp', LATE)
    world = finish_world(
        black, finish(EARLY, 'Black', black.form_key), recipe('000820:Early.esp', EARLY),
        finish(LATE, 'BlackDearer', black.form_key, {'Property': 'Value', 'Value': 50}), *late_recipes)

    assert by_form_key(build(Config(()), world)) == {
        made.form_key: {**made.document, 'Conditions': [NEVER]} for made in late_recipes}


def test_paintjobs_that_fit_no_item_keep_their_recipes() -> None:
    black = swap('000810:Early.esp', (RECEIVER, 'black\\receiver.bgsm'))
    world = finish_world(
        black, paintjob(EARLY, 'Black', keywords=('0C0C0C:Early.esp',)), recipe('000820:Early.esp', EARLY),
        paintjob(LATE, 'BlackToo', keywords=('0C0C0C:Early.esp',)), recipe('000821:Late.esp', LATE))
    for unfitting in (world.records[EARLY], world.records[LATE]):
        unfitting.document['Properties'] = [{'Property': 'MaterialSwaps', 'Record': black.form_key}]

    assert by_form_key(build(Config(()), world)) == {}


@pytest.mark.parametrize(('first', 'second', 'stays'), [
    ('000900:Early.esp', '000801:Late.esp', '000900:Early.esp'),
    ('000900:Early.esp', '000801:Early.esp', '000801:Early.esp'),
])
def test_the_paintjob_that_stays_is_the_earliest_loading_plugins_then_the_lowest_formid(first: str, second: str, stays: str) -> None:
    black = swap('000810:Early.esp', (RECEIVER, 'black\\receiver.bgsm'))
    world = finish_world(
        black, finish(first, 'First', black.form_key), recipe('000820:Early.esp', first),
        finish(second, 'Second', black.form_key), recipe('000821:Late.esp', second))

    [switched_off] = by_form_key(build(Config(()), world)).values()
    assert switched_off['CreatedObject'] != stays


BLACK = '000810:Early.esp'
PAINT_POINT = '1E32C9:Fallout4.esm'


def pair_world(second: Record, *more: Record) -> FakeWorld:
    return finish_world(
        swap(BLACK, (RECEIVER, 'black\\receiver.bgsm')), finish(EARLY, 'Black', BLACK), recipe('000820:Early.esp', EARLY),
        second, recipe('000821:Late.esp', LATE), *more)


@pytest.mark.parametrize('more', [
    (finish(LATE, 'Red', '000811:Late.esp'), swap('000811:Late.esp', (RECEIVER, 'red\\receiver.bgsm'))),
    (finish(LATE, 'Remapped', BLACK, {'Property': 'ColorRemappingIndex', 'Value': 0.5}),),
    (finish(LATE, 'RemappedReceiver', '000811:Late.esp'), Record('000811:Late.esp', None, 'mswp', {'Substitutions': [
        {'OriginalMaterial': RECEIVER, 'ReplacementMaterial': 'black\\receiver.bgsm', 'ColorRemappingIndex': 0.5}]})),
    (finish(LATE, 'Lighter', BLACK, {'Property': 'Weight', 'Value': -1.0}),),
    (finish(LATE, 'Painted', BLACK, attach_point=PAINT_POINT), record(PAINT_POINT, 'ap_gun_Paint', 'kywd'),
     Record(GUN, 'SMG', 'weap', {**gun().document, 'AttachParentSlots': [AP, PAINT_POINT]})),
])
def test_paintjobs_that_differ_in_how_they_look_or_play_on_an_item_both_stay(more: tuple[Record, ...]) -> None:
    assert by_form_key(build(Config(()), pair_world(*more))) == {}


@pytest.mark.parametrize('more', [
    (finish(LATE, 'BlackBarrel', '000811:Late.esp'),
     swap('000811:Late.esp', (RECEIVER, 'black\\receiver.bgsm'), (BARREL, 'red\\barrel.bgsm'))),
    (finish(LATE, 'BlackSpelled', '000811:Late.esp'),
     swap('000811:Late.esp', ('Materials\\weapons/combatshotgun/tgunreceiver.bgsm', 'Black\\Receiver.BGSM'))),
    (finish(LATE, 'BlackAndNothing', BLACK, {'Property': 'MaterialSwaps'}),),
])
def test_paintjobs_that_differ_only_where_the_item_cannot_show_it_look_the_same_on_it(more: tuple[Record, ...]) -> None:
    assert list(by_form_key(build(Config(()), pair_world(*more)))) == ['000821:Late.esp']


LINING = '1C7B2A:Fallout4.esm'


def lined_gun() -> Record:
    return Record(GUN, 'SMG', 'weap', {**gun().document, 'AttachParentSlots': [AP, LINING]})


@pytest.mark.parametrize('records', [
    (finish(EARLY, 'Lining', BLACK, attach_point=LINING), recipe('000820:Early.esp', EARLY),
     finish(LATE, 'LiningToo', BLACK, attach_point=LINING), recipe('000821:Late.esp', LATE)),
    (paintjob(EARLY, 'Standard'), recipe('000820:Early.esp', EARLY), paintjob(LATE, 'StandardToo'), recipe('000821:Late.esp', LATE)),
    (finish(EARLY, 'Black', BLACK), finish(LATE, 'BlackToo', BLACK), recipe('000821:Late.esp', LATE)),
])
def test_an_object_mod_that_is_no_paintjob_neither_stays_nor_goes(records: tuple[Record, ...]) -> None:
    world = finish_world(record(LINING, 'ap_PowerArmor_Lining', 'kywd'), lined_gun(), swap(BLACK, (RECEIVER, 'black\\receiver.bgsm')), *records)

    assert by_form_key(build(Config(()), world)) == {}


RECEIVER_POINT = '0BB8D2:Fallout4.esm'
BARREL_POINT = '0BB8D3:Fallout4.esm'
RED_BARREL = '000811:Early.esp'
BLUE_BARREL = '000812:Late.esp'


def barrel_pair(*more: Record) -> FakeWorld:
    return finish_world(
        swap(RED_BARREL, (RECEIVER, 'black\\receiver.bgsm'), (BARREL, 'red\\barrel.bgsm')),
        swap(BLUE_BARREL, (RECEIVER, 'black\\receiver.bgsm'), (BARREL, 'blue\\barrel.bgsm')),
        finish(EARLY, 'Red', RED_BARREL), recipe('000820:Early.esp', EARLY), finish(LATE, 'Blue', BLUE_BARREL),
        recipe('000821:Late.esp', LATE), *more)


def part(form_key: str, editor_id: str, attach_point: str, slots: tuple[str, ...] = (), *materials: str) -> Record:
    document: medit.JsonRecord = {
        'FormKey': form_key, 'EditorID': editor_id, 'AttachPoint': attach_point, 'TargetOmodKeywords': [MATERIAL],
        'AttachParentSlots': list(slots)}
    if materials:
        document['Model'] = model(*materials)
    return Record(form_key, editor_id, 'omod', document)


def test_an_items_materials_include_those_of_the_parts_that_attach_to_it_and_to_its_parts() -> None:
    receiver = part('0D4C9B:Fallout4.esm', 'mod_SMG_Receiver', RECEIVER_POINT, (BARREL_POINT,))
    barrel = part('0D4C9C:Fallout4.esm', 'mod_SMG_Barrel', BARREL_POINT, (), BARREL)
    smg = Record(GUN, 'SMG', 'weap', {**gun(GUN, 'SMG', RECEIVER).document, 'AttachParentSlots': [AP, RECEIVER_POINT]})

    assert by_form_key(build(Config(()), barrel_pair(receiver, barrel, smg))) == {}


ARMOR = '11D3C3:Fallout4.esm'
ARMOR_ADDON = '11D3B3:Fallout4.esm'


@pytest.mark.parametrize(('armature_materials', 'switched_off'), [((BARREL,), 0), ((), 1)])
def test_an_armors_materials_are_those_of_its_model_and_its_armatures_models(
        armature_materials: tuple[str, ...], switched_off: int) -> None:
    armor = Record(ARMOR, 'Armor_Combat_Torso', 'armo', {
        'FormKey': ARMOR, 'EditorID': 'Armor_Combat_Torso', 'AttachParentSlots': [AP], 'Keywords': [MATERIAL],
        'WorldModel': {'Male': {'Model': model(RECEIVER)}}, 'Armatures': [{'AddonIndex': 1, 'ArmorAddon': ARMOR_ADDON}]})
    armature = Record(ARMOR_ADDON, 'AA_Combat_Torso', 'arma', {
        'FormKey': ARMOR_ADDON, 'EditorID': 'AA_Combat_Torso', 'WorldModel': {'Female': model(*armature_materials)}})
    world = barrel_pair(armor, armature)
    del world.records[GUN]

    assert len(by_form_key(build(Config(()), world))) == switched_off


def test_on_an_item_whose_model_data_lists_none_of_their_materials_paintjobs_compare_by_their_whole_swaps() -> None:
    world = finish_world(
        Record(GUN, 'SMG', 'weap', {**gun().document, 'Model': {'File': 'Weapons\\SMG\\SMG.nif'}}),
        swap(RED_BARREL, (BARREL, 'red\\barrel.bgsm')), swap(BLUE_BARREL, (BARREL, 'blue\\barrel.bgsm')),
        finish(EARLY, 'Red', RED_BARREL), recipe('000820:Early.esp', EARLY), finish(LATE, 'Blue', BLUE_BARREL),
        recipe('000821:Late.esp', LATE))

    assert by_form_key(build(Config(()), world)) == {}


OTHER_GUN = '0C1A6E:Fallout4.esm'
FAMILY = '1790F7:Fallout4.esm'
SWAPPABLE = '04A0D7:Fallout4.esm'
PLAIN = '004CFD:LunarArsenal.esp'


def keyword(form_key: str, editor_id: str, keyword_type: str) -> Record:
    return Record(form_key, editor_id, 'kywd', {'FormKey': form_key, 'EditorID': editor_id, 'Type': keyword_type})


def barrelled_gun(*keywords: str) -> Record:
    barrelled = gun(OTHER_GUN, 'CombatRifle', RECEIVER, BARREL)
    barrelled.document['Keywords'] = [*barrelled.document['Keywords'], *keywords]
    return barrelled


def test_a_paintjob_that_stays_on_only_some_of_the_items_it_reaches_targets_their_own_keyword_too() -> None:
    swappable_armor = Record(ARMOR, 'Armor_Combat_Torso', 'armo', {'FormKey': ARMOR, 'Keywords': [SWAPPABLE]})
    world = barrel_pair(
        keyword(FAMILY, 'ma_CombatRifle', 'ModAssociation'), keyword(SWAPPABLE, 'ma_WeaponMaterialSwaps', 'ModAssociation'),
        keyword(PLAIN, 'arsenal_prewar', 'None'), barrelled_gun(SWAPPABLE, PLAIN, FAMILY), swappable_armor)

    blue = world.records[LATE].document
    assert by_form_key(build(Config(()), world)) == {LATE: {**blue, 'TargetOmodKeywords': [MATERIAL, FAMILY]}}


def test_an_item_that_no_keyword_sets_apart_from_the_others_a_paintjob_reaches_gets_one_of_its_own() -> None:
    null_muzzle = keyword('1C9E78:Fallout4.esm', 'ma_CanHaveNullMuzzle', 'ModAssociation')
    built = by_form_key(build(Config(()), barrel_pair(null_muzzle, barrelled_gun())))

    [made] = [document for document in built.values() if document.get('Type') == 'ModAssociation']
    assert made['EditorID'] == 'ma_000802_Late_esp'
    assert built[LATE]['TargetOmodKeywords'] == [MATERIAL, made['FormKey']]
    assert built[OTHER_GUN]['Keywords'] == [*barrelled_gun().document['Keywords'], made['FormKey']]
    assert set(built) == {LATE, OTHER_GUN, made['FormKey']}


def test_a_faction_carries_on_an_item_the_paintjob_that_stays_there_in_place_of_its_own_that_looks_the_same() -> None:
    staying = '1F0001:Fallout4.esm'
    world = vault_world(
        swap(BLACK, (RECEIVER, 'black\\receiver.bgsm')), finish(staying, 'Black', BLACK), recipe('1F0002:Fallout4.esm', staying),
        finish(PAINT, 'Paint', BLACK), recipe('000862:Paints.esp', PAINT))
    made = by_form_key(build(Config((vault_tec(),)), world)).values()

    modcol = next(document for document in made if document.get('EditorID', '').startswith('modcol_VaultTec_'))
    assert modcol['Includes'] == [{'Mod': staying, 'DoNotUseAll': True}]


def test_each_paintjob_that_needs_a_keyword_made_gets_its_own_whatever_its_editor_id() -> None:
    def painted(form_key: str) -> Record:
        return Record(form_key, 'Gun', 'weap', {**gun(form_key, 'Gun', RECEIVER, BARREL).document, 'AttachParentSlots': [AP, PAINT_POINT]})
    world = barrel_pair(
        record(PAINT_POINT, 'ap_gun_Paint', 'kywd'), painted(GUN), painted(OTHER_GUN),
        finish('000803:Early.esp', 'Red', RED_BARREL, attach_point=PAINT_POINT), recipe('000823:Early.esp', '000803:Early.esp'),
        finish('000804:Late.esp', 'Blue', BLUE_BARREL, attach_point=PAINT_POINT), recipe('000824:Late.esp', '000804:Late.esp'))
    world.records[GUN].document['Model'] = model(RECEIVER)
    built = by_form_key(build(Config(()), world))

    made = {document['FormKey'] for document in built.values() if document.get('Type') == 'ModAssociation'}
    assert len(made) == 2
    assert {built[LATE]['TargetOmodKeywords'][-1], built['000804:Late.esp']['TargetOmodKeywords'][-1]} == made
