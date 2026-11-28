import pytest

from config import Config, ConfigError, Faction, parse_config

VAULT_TEC = {
    'name': 'VaultTec',
    'game_factions': ['CrimeVault81'],
    'name_patterns': ['^MQ101VaultTec'],
    'paintjobs': ['mod_Clothes_Bathrobe_VaultTec'],
}


def test_a_faction_holds_what_the_file_gives() -> None:
    config = parse_config({'factions': [{**VAULT_TEC, 'keyword': 'if_tmp_PA_Military'}]})

    assert config == Config(factions=(Faction(
        name='VaultTec', game_factions=('CrimeVault81',), name_patterns=('^MQ101VaultTec',),
        paintjobs=('mod_Clothes_Bathrobe_VaultTec',), keyword='if_tmp_PA_Military'),))


def test_game_factions_name_patterns_and_keyword_are_optional() -> None:
    config = parse_config({'factions': [{'name': 'VaultTec', 'paintjobs': ['mod_a']}]})

    assert config.factions == (Faction(
        name='VaultTec', game_factions=(), name_patterns=(), paintjobs=('mod_a',), keyword=None),)


@pytest.mark.parametrize('raw', [
    [],
    {},
    {'factions': {}},
    {'factions': [{**VAULT_TEC, 'colour': 'blue'}]},
    {'factions': [{'name': 'VaultTec'}]},
    {'factions': [{**VAULT_TEC, 'paintjobs': 'mod_a'}]},
    {'factions': [{**VAULT_TEC, 'game_factions': [3]}]},
    {'factions': [{**VAULT_TEC, 'keyword': 3}]},
    {'factions': [{**VAULT_TEC, 'name': 'Vault Tec'}]},
    {'factions': [{**VAULT_TEC, 'name_patterns': ['(']}]},
    {'factions': [VAULT_TEC, VAULT_TEC]},
    {'factions': [{**VAULT_TEC, 'keyword': 'if_tmp_a'}, {**VAULT_TEC, 'name': 'Other', 'keyword': 'if_tmp_a'}]},
])
def test_a_file_of_the_wrong_shape_is_refused(raw: object) -> None:
    with pytest.raises(ConfigError):
        parse_config(raw)
