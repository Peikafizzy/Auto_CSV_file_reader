import pytest

from src.services.discovery.machine_handlers import (
    get_machine_handlers,
    register_machine_handlers,
)


def test_nordson_resolves_discovery_and_processor():
    handlers = get_machine_handlers("NORDSON")

    assert callable(handlers.discovery)
    assert callable(handlers.processor)


def test_nemstek_resolves_discovery_without_wrong_processor():
    handlers = get_machine_handlers("nemstek")

    assert callable(handlers.discovery)
    assert handlers.processor is None


def test_missing_machine_type_fails_with_clear_error():
    with pytest.raises(
        ValueError,
        match="missing a valid machine_type",
    ):
        get_machine_handlers(None)


def test_unknown_machine_type_fails_with_supported_types():
    with pytest.raises(
        ValueError,
        match="Registered types: nemstek, nordson",
    ):
        get_machine_handlers("unknown")


def test_registry_can_accept_an_additional_handler():
    def discovery(_root):
        return []

    register_machine_handlers(
        "test_machine",
        discovery=discovery,
    )

    handlers = get_machine_handlers("test_machine")

    assert handlers.discovery is discovery
    assert handlers.processor is None