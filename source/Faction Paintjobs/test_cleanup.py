from cleanup import Replacer, replacer

PAINTJOB = {'FormKey': '000800:Paints.esp', 'EditorID': 'mod_Armor_Paint'}
OVERRIDE = {'FormKey': '000E21:Fallout4.esm', 'EditorID': 'co_Armor'}


def test_a_replacer_holds_every_record_and_the_flags_of_its_authors_plugin() -> None:
    header = {'ModKey': 'Paints.esp', 'ModHeader': {'Flags': ['Small'], 'Stats': {'Version': 0.95}}}

    assert replacer(header, [PAINTJOB, OVERRIDE]) == Replacer(records=[PAINTJOB, OVERRIDE], flags=['Small'])


def test_a_plugin_whose_header_has_no_flags_makes_a_replacer_with_none() -> None:
    assert replacer({'ModKey': 'Paints.esp', 'ModHeader': {}}, [PAINTJOB]).flags == []
