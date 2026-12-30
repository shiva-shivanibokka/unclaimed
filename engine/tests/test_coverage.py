"""Every PolicyEngine input our programs read is classified in the dictionary (asked,
derived, assumed, or out of scope), so nothing is silently defaulted without a decision.
Traces the engine over the coverage grid (slow: about 13 minutes)."""

import pytest

from unclaimed_engine.coverage import grid, traced_inputs
from unclaimed_engine.dictionary import load


@pytest.mark.slow
def test_every_input_read_is_classified():
    read = traced_inputs(grid(incomes=(0, 15_000, 35_000)))

    # Without this the test passes when the trace returns nothing, which is the
    # one way it can be wrong and still be green: `unclassified` is then empty
    # for exactly the reason an all-clear run is. traced_inputs rests entirely
    # on PolicyEngine's tracer (coverage.py:94), so an upgrade that changed the
    # tracer's shape would retire the repo's flagship safety net in silence,
    # after thirteen minutes of looking like it ran. The floor sits far below
    # the real count rather than near it: this asserts that tracing happened at
    # all, and is not a second, brittle assertion about how much.
    assert len(read) > 100, (
        f"the trace returned {len(read)} inputs, so this test checked almost "
        f"nothing -- PolicyEngine's tracer API has probably changed shape"
    )

    unclassified = sorted(set(read) - set(load().buckets()))
    assert not unclassified, f"{len(unclassified)} inputs read but not in the dictionary: {unclassified}"
