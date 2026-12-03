"""Writes the FIS add-ons, the tag configuration and the tag groups, into the mod folder the build runs it in."""
import logging
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from tagging import tag_set

CONFIG = Path(__file__).with_name('fis.toml')
ADD_ON = 'LitR - Item Sorter.xml'
TAG_CONFIGURATION = Path('Interface/ItemSorter/FIS/TagConfiguration.Addons') / ADD_ON
TAG_GROUPS = Path('Interface/ItemSorter/FIS/Categories.Addons') / ADD_ON
ICON_LIBRARY = 'FallUI_IconLib.swf'
PIPBOY_WEAPONS = 'pip_weapons'
CONTAINER_WEAPONS = 'con_weapons'
ALL = 'all'

log = logging.getLogger('item_sorter')


@dataclass(frozen=True)
class Icon:
    icon: str
    colour: str


@dataclass(frozen=True)
class TagGroup:
    id: str
    name: str
    icon_tag: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Config:
    """fis_tags are the tags FIS's own configuration gives an icon; icons gives the rest theirs. weapons is the weapon tab's tag groups,
    in order."""
    fis_tags: frozenset[str]
    icons: Mapping[str, Icon]
    weapons: tuple[TagGroup, ...]

    @classmethod
    def load(cls, path: Path) -> 'Config':
        with path.open('rb') as file:
            data = tomllib.load(file)
        return cls(
            frozenset(data['fis_tags']),
            {tag: Icon(entry['icon'], entry['colour']) for tag, entry in data.get('icons', {}).items()},
            tuple(TagGroup(group['id'], group['name'], group['icon_tag'], tuple(group['tags'])) for group in data['weapons']))


def problems(tags: frozenset[str], config: Config) -> list[str]:
    """Why the add-ons would leave a tag without an icon or a tag group, or name a tag the classification never gives."""
    grouped = [tag for group in config.weapons for tag in group.tags]
    found = [f'{tag} has no icon' for tag in sorted(tags - config.fis_tags - config.icons.keys())]
    found += [f'{tag} is in no tag group' for tag in sorted(tags - set(grouped))]
    found += [f'{tag} is in a tag group but the classification never gives it' for tag in sorted(set(grouped) - tags)]
    found += [f'{tag} is in more than one tag group' for tag in sorted({tag for tag in grouped if grouped.count(tag) > 1})]
    return found


def tag_configuration(config: Config) -> str:
    root = ElementTree.Element('TagConfiguration')
    tags = ElementTree.SubElement(root, 'tags', iconLibraryFile=ICON_LIBRARY)
    for tag, icon in sorted(config.icons.items()):
        ElementTree.SubElement(tags, 'tag', keyword=tag, icon=icon.icon, colorname=icon.colour)
    return _text(root)


def tag_groups(config: Config) -> str:
    root = ElementTree.Element('TagCategories')
    groups = ElementTree.SubElement(root, 'taggroups')
    for group in config.weapons:
        ElementTree.SubElement(groups, 'taggroup', id=group.id, icontag=group.icon_tag, name=group.name, tags=','.join(group.tags))
    ids = [group.id for group in config.weapons]
    pipboy = ElementTree.SubElement(root, 'pipboy')
    ElementTree.SubElement(pipboy, 'tab', id=PIPBOY_WEAPONS, taggroups=','.join([ALL, *ids]))
    container = ElementTree.SubElement(root, 'container')
    ElementTree.SubElement(container, 'tab', id=CONTAINER_WEAPONS, taggroups=','.join(ids))
    return _text(root)


def _text(root: ElementTree.Element) -> str:
    ElementTree.indent(root, space='\t')
    return '<?xml version="1.0"?>\n' + ElementTree.tostring(root, encoding='unicode') + '\n'


def write(folder: Path, tags: frozenset[str], config: Config) -> None:
    found = problems(tags, config)
    if found:
        raise ValueError('; '.join(found))
    for path, text in ((TAG_CONFIGURATION, tag_configuration(config)), (TAG_GROUPS, tag_groups(config))):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding='utf-8')


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    write(Path.cwd(), tag_set(), Config.load(CONFIG))
    log.info('wrote %s and %s', TAG_CONFIGURATION, TAG_GROUPS)


if __name__ == '__main__':
    main()
