"""Each paintjob's tier."""
import re
from collections.abc import Mapping

from world import Paintjob


def default_tier(paintjobs: Mapping[str, Paintjob], words: frozenset[str]) -> frozenset[str]:
    """Each "no paint", and each paintjob with one of the words in its name."""
    return frozenset(
        key for key, paintjob in paintjobs.items()
        if paintjob.is_no_paint or any(re.search(rf'\b{re.escape(word)}\b', paintjob.name, re.IGNORECASE) for word in words))
