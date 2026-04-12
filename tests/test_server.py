"""Tests for llamagotchi-pet-mcp server."""

import pytest
from llamagotchi_pet_mcp.server import (
    init_pet_state,
    get_pet_state,
    apply_decay,
    observe_pet,
    feed_pet,
    play_with_pet,
    heal_pet,
    put_to_sleep,
    give_treat,
)


@pytest.fixture(autouse=True)
def reset_pet_state():
    """Reset pet state before and after each test."""
    init_pet_state({"hunger": 50, "happiness": 50, "sickness": 0, "energy": 50, "turn": 1})
    yield
    init_pet_state({"hunger": 50, "happiness": 50, "sickness": 0, "energy": 50, "turn": 1})


def test_initial_state_default():
    """Test that pet initializes with default values."""
    init_pet_state()
    state = get_pet_state()
    assert state["hunger"] == 50
    assert state["happiness"] == 50
    assert state["sickness"] == 0
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_initial_state_custom():
    """Test that pet initializes with custom values."""
    initial_state = {"hunger": 20, "happiness": 80, "sickness": 10, "energy": 30, "turn": 5}
    init_pet_state(initial_state)
    state = get_pet_state()
    assert state["hunger"] == 20
    assert state["happiness"] == 80
    assert state["sickness"] == 10
    assert state["energy"] == 30
    assert state["turn"] == 5


def test_initial_state_clamping():
    """Test that initial state values are clamped to 0-100."""
    initial_state = {"hunger": -10, "happiness": 150, "sickness": 50}
    init_pet_state(initial_state)
    state = get_pet_state()
    assert state["hunger"] == 0  # Clamped to 0
    assert state["happiness"] == 100  # Clamped to 100
    assert state["sickness"] == 50  # Within range
    # Unchanged values should remain default
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_observe_pet():
    """Test observe_pet returns current state as JSON."""
    init_pet_state({"hunger": 30, "happiness": 70})
    result = observe_pet()
    import json
    state = json.loads(result)
    assert state["hunger"] == 30
    assert state["happiness"] == 70
    assert state["sickness"] == 0
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_feed_pet():
    """Test feed_pet decreases hunger and increases happiness."""
    init_pet_state({"hunger": 50, "happiness": 50})
    result = feed_pet()
    import json
    state = json.loads(result)
    assert state["hunger"] == 40  # 50 - 10
    assert state["happiness"] == 55  # 50 + 5
    assert state["sickness"] == 0
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_feed_pet_clamping():
    """Test feed_pet clamps at boundaries."""
    # Test hunger clamping at 0
    init_pet_state({"hunger": 5, "happiness": 50})
    result = feed_pet()
    import json
    state = json.loads(result)
    assert state["hunger"] == 0  # Should not go below 0
    assert state["happiness"] == 55

    # Test happiness clamping at 100
    init_pet_state({"hunger": 50, "happiness": 98})
    result = feed_pet()
    state = json.loads(result)
    assert state["hunger"] == 40
    assert state["happiness"] == 100  # Should not go above 100


def test_play_with_pet():
    """Test play_with_pet increases happiness and decreases energy."""
    init_pet_state({"happiness": 50, "energy": 50})
    result = play_with_pet()
    import json
    state = json.loads(result)
    assert state["happiness"] == 60  # 50 + 10
    assert state["energy"] == 40  # 50 - 10
    assert state["hunger"] == 50
    assert state["sickness"] == 0
    assert state["turn"] == 1


def test_play_with_pet_clamping():
    """Test play_with_pet clamps at boundaries."""
    # Test happiness clamping at 100
    init_pet_state({"happiness": 95, "energy": 50})
    result = play_with_pet()
    import json
    state = json.loads(result)
    assert state["happiness"] == 100  # Should not go above 100
    assert state["energy"] == 40

    # Test energy clamping at 0
    init_pet_state({"happiness": 50, "energy": 5})
    result = play_with_pet()
    state = json.loads(result)
    assert state["happiness"] == 60
    assert state["energy"] == 0  # Should not go below 0


def test_heal_pet():
    """Test heal_pet decreases sickness."""
    init_pet_state({"sickness": 50})
    result = heal_pet()
    import json
    state = json.loads(result)
    assert state["sickness"] == 35  # 50 - 15
    assert state["hunger"] == 50
    assert state["happiness"] == 50
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_heal_pet_clamping():
    """Test heal_pet clamps at 0."""
    init_pet_state({"sickness": 10})
    result = heal_pet()
    import json
    state = json.loads(result)
    assert state["sickness"] == 0  # Should not go below 0


def test_put_to_sleep():
    """Test put_to_sleep increases energy."""
    init_pet_state({"energy": 50})
    result = put_to_sleep()
    import json
    state = json.loads(result)
    assert state["energy"] == 70  # 50 + 20
    assert state["hunger"] == 50
    assert state["happiness"] == 50
    assert state["sickness"] == 0
    assert state["turn"] == 1


def test_put_to_sleep_clamping():
    """Test put_to_sleep clamps at 100."""
    init_pet_state({"energy": 95})
    result = put_to_sleep()
    import json
    state = json.loads(result)
    assert state["energy"] == 100  # Should not go above 100


def test_give_treat():
    """Test give_treat increases happiness."""
    init_pet_state({"happiness": 50})
    result = give_treat()
    import json
    state = json.loads(result)
    assert state["happiness"] == 55  # 50 + 5
    assert state["hunger"] == 50
    assert state["sickness"] == 0
    assert state["energy"] == 50
    assert state["turn"] == 1


def test_give_treat_clamping():
    """Test give_treat clamps at 100."""
    init_pet_state({"happiness": 98})
    result = give_treat()
    import json
    state = json.loads(result)
    assert state["happiness"] == 100  # Should not go above 100


def test_multiple_operations():
    """Test multiple operations in sequence."""
    init_pet_state()

    # Feed pet
    feed_pet()
    state = get_pet_state()
    assert state["hunger"] == 40
    assert state["happiness"] == 55

    # Play with pet
    play_with_pet()
    state = get_pet_state()
    assert state["happiness"] == 65
    assert state["energy"] == 40

    # Heal pet
    heal_pet()
    state = get_pet_state()
    assert state["sickness"] == 0

    # Give treat
    give_treat()
    state = get_pet_state()
    assert state["happiness"] == 70

    # Put to sleep
    put_to_sleep()
    state = get_pet_state()
    assert state["energy"] == 60


def test_apply_decay():
    """Test that apply_decay modifies state correctly."""
    init_pet_state({"hunger": 50, "happiness": 50, "sickness": 0, "energy": 50, "turn": 1})
    apply_decay()
    state = get_pet_state()
    assert state["hunger"] == 55  # +5
    assert state["energy"] == 47  # -3
    assert state["sickness"] == 1  # +1
    assert state["turn"] == 2  # +1


def test_apply_decay_clamping():
    """Test that apply_decay respects boundaries."""
    # Test hunger clamping at 100
    init_pet_state({"hunger": 98, "energy": 50, "sickness": 99})
    apply_decay()
    state = get_pet_state()
    assert state["hunger"] == 100  # Clamped to 100
    assert state["sickness"] == 100  # Clamped to 100

    # Test energy clamping at 0
    init_pet_state({"hunger": 50, "energy": 2, "sickness": 0})
    apply_decay()
    state = get_pet_state()
    assert state["energy"] == 0  # Clamped to 0


def test_state_independence():
    """Test that modifying returned state doesn't affect internal state."""
    init_pet_state({"hunger": 50})
    state_copy = get_pet_state()
    state_copy["hunger"] = 999  # Modify the copy
    assert get_pet_state()["hunger"] == 50  # Original should be unchanged
