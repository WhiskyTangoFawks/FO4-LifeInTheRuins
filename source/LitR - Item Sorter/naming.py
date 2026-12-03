"""The naming order of each naming rule group, with the tagging's tag rules."""
from collections.abc import Sequence

from tagging import TagRule, is_label, label
from world import NameRule, NamingGroup


def with_tags(group: NamingGroup, rules: Sequence[TagRule]) -> NamingGroup:
    """The group with the tag rules as its first rule set, which the game puts first in the name. A first rule set of tags only, an
    earlier sorter's, gives way to them."""
    tags = tuple(NameRule(label(rule.tag), rule.keywords, 0) for rule in rules)
    rest = group.rule_sets[1:] if group.rule_sets and _is_tags(group.rule_sets[0]) else group.rule_sets
    return NamingGroup(group.form_key, group.editor_id, (tags, *rest))


def _is_tags(rule_set: Sequence[NameRule]) -> bool:
    return bool(rule_set) and all(is_label(rule.text) for rule in rule_set)
