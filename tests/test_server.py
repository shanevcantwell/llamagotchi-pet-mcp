"""Tests for llamagotchi-pet-mcp server."""

import pytest
from src.llamagotchi_pet_mcp.server import LlamaGotchiPet, get_pet, set_pet_instance


def test_initial_state_default():
    """Test that pet initializes with default values."""
    pet = LlamaGotchiPet()
    assert pet.state["hunger"] == 50
    assert pet.state["happiness"] == 50
    assert pet.state["sickness"] == 0
    assert pet.state["energy"] == 50
    assert pet.state["turn"] == 1


def test_initial_state_custom():
    """Test that pet initializes with custom values."""
    initial_state = {"hunger": 20, "happiness": 80, "sickness": 10, "energy": 30, "turn": 5}
    pet = LlamaGotchiPet(initial_state)
    assert pet.state["hunger"] == 20
    assert pet.state["happiness"] == 80
    assert pet.state["sickness"] == 10
    assert pet.state["energy"] == 30
    assert pet.state["turn"] == 5


def test_initial_state_clamping():
    """Test that initial state values are clamped to 0-100."""
    initial_state = {"hunger": -10, "happiness": 150, "sickness": 50}
    pet = LlamaGotchiPet(initial_state)
    assert pet.state["hunger"] == 0  # Clamped to 0
    assert pet.state["happiness"] == 100  # Clamped to 100
    assert pet.state["sickness"] == 50  # Within range
    # Unchanged values should remain default
    assert pet.state["energy"] == 50
    assert pet.state["turn"] == 1


def test_observe_pet():
    """Test observe_pet returns current state."""
    pet = LlamaGotchiPet({"hunger": 30, "happiness": 70})
    result = pet.observe_pet()
    assert result["hunger"] == 30
    assert result["happiness"] == 70
    assert result["sickness"] == 0
    assert result["energy"] == 50
    assert result["turn"] == 1
    # Ensure it's a copy, not the same object
    assert result is not pet.state


def test_feed_pet():
    """Test feed_pet decreases hunger and increases happiness."""
    pet = LlamaGotchiPet({"hunger": 50, "happiness": 50})
    result = pet.feed_pet()
    assert result["hunger"] == 40  # 50 - 10
    assert result["happiness"] == 55  # 50 + 5
    assert result["sickness"] == 0
    assert result["energy"] == 50
    assert result["turn"] == 1


def test_feed_pet_clamping():
    """Test feed_pet clamps at boundaries."""
    # Test hunger clamping at 0
    pet = LlamaGotchiPet({"hunger": 5, "happiness": 50})
    result = pet.feed_pet()
    assert result["hunger"] == 0  # Should not go below 0
    assert result["happiness"] == 55

    # Test happiness clamping at 100
    pet = LlamaGotchiPet({"hunger": 50, "happiness": 98})
    result = pet.feed_pet()
    assert result["hunger"] == 40
    assert result["happiness"] == 100  # Should not go above 100


def test_play_with_pet():
    """Test play_with_pet increases happiness and decreases energy."""
    pet = LlamaGotchiPet({"happiness": 50, "energy": 50})
    result = pet.play_with_pet()
    assert result["happiness"] == 60  # 50 + 10
    assert result["energy"] == 40  # 50 - 10
    assert result["hunger"] == 50
    assert result["sickness"] == 0
    assert result["turn"] == 1


def test_play_with_pet_clamping():
    """Test play_with_pet clamps at boundaries."""
    # Test happiness clamping at 100
    pet = LlamaGotchiPet({"happiness": 95, "energy": 50})
    result = pet.play_with_pet()
    assert result["happiness"] == 100  # Should not go above 100
    assert result["energy"] == 40

    # Test energy clamping at 0
    pet = LlamaGotchiPet({"happiness": 50, "energy": 5})
    result = pet.play_with_pet()
    assert result["happiness"] == 60
    assert result["energy"] == 0  # Should not go below 0


def test_heal_pet():
    """Test heal_pet decreases sickness."""
    pet = LlamaGotchiPet({"sickness": 50})
    result = pet.heal_pet()
    assert result["sickness"] == 35  # 50 - 15
    assert result["hunger"] == 50
    assert result["happiness"] == 50
    assert result["energy"] == 50
    assert result["turn"] == 1


def test_heal_pet_clamping():
    """Test heal_pet clamps at 0."""
    pet = LlamaGotchiPet({"sickness": 10})
    result = pet.heal_pet()
    assert result["sickness"] == 0  # Should not go below 0


def test_put_to_sleep():
    """Test put_to_sleep increases energy."""
    pet = LlamaGotchiPet({"energy": 50})
    result = pet.put_to_sleep()
    assert result["energy"] == 70  # 50 + 20
    assert result["hunger"] == 50
    assert result["happiness"] == 50
    assert result["sickness"] == 0
    assert result["turn"] == 1


def test_put_to_sleep_clamping():
    """Test put_to_sleep clamps at 100."""
    pet = LlamaGotchiPet({"energy": 95})
    result = pet.put_to_sleep()
    assert result["energy"] == 100  # Should not go above 100


def test_give_treat():
    """Test give_treat increases happiness."""
    pet = LlamaGotchiPet({"happiness": 50})
    result = pet.give_treat()
    assert result["happiness"] == 55  # 50 + 5
    assert result["hunger"] == 50
    assert result["sickness"] == 0
    assert result["energy"] == 50
    assert result["turn"] == 1


def test_give_treat_clamping():
    """Test give_treat clamps at 100."""
    pet = LlamaGotchiPet({"happiness": 98})
    result = pet.give_treat()
    assert result["happiness"] == 100  # Should not go above 100


def test_multiple_operations():
    """Test multiple operations in sequence."""
    pet = LlamaGotchiPet()

    # Feed pet
    pet.feed_pet()
    assert pet.state["hunger"] == 40
    assert pet.state["happiness"] == 55

    # Play with pet
    pet.play_with_pet()
    assert pet.state["happiness"] == 65
    assert pet.state["energy"] == 40

    # Heal pet
    pet.heal_pet()
    assert pet.state["sickness"] == 0

    # Give treat
    pet.give_treat()
    assert pet.state["happiness"] == 70

    # Put to sleep
    pet.put_to_sleep()
    assert pet.state["energy"] == 60


def test_get_pet_singleton():
    """Test that get_pet returns the same instance."""
    pet1 = get_pet()
    pet2 = get_pet()
    assert pet1 is pet2


def test_set_pet_instance():
    """Test that set_pet_instance works for testing."""
    original_pet = get_pet()
    test_pet = LlamaGotchiPet({"hunger": 100, "happiness": 0})
    set_pet_instance(test_pet)

    try:
        current_pet = get_pet()
        assert current_pet is test_pet
        assert current_pet.state["hunger"] == 100
        assert current_pet.state["happiness"] == 0
    finally:
        # Reset to avoid affecting other tests
        set_pet_instance(LlamaGotchiPet())


def test_state_dict_independence():
    """Test that modifying returned state doesn't affect internal state."""
    pet = LlamaGotchiPet({"hunger": 50})
    state_copy = pet.observe_pet()
    state_copy["hunger"] = 999  # Modify the copy
    assert pet.state["hunger"] == 50  # Original should be unchanged