from __future__ import annotations

import pytest

from etl_pipeline.exceptions import ComponentNotFoundError
from etl_pipeline.registry import Registry


class Greeter:
    def __init__(self, name: str = "world") -> None:
        self.name = name


def test_register_and_create_by_name() -> None:
    registry: Registry[Greeter] = Registry("greeter")
    registry.register("basic")(Greeter)

    instance = registry.create("basic", name="Ada")

    assert isinstance(instance, Greeter)
    assert instance.name == "Ada"


def test_duplicate_registration_raises() -> None:
    registry: Registry[Greeter] = Registry("greeter")
    registry.register("basic")(Greeter)

    with pytest.raises(ValueError, match="already registered"):
        registry.register("basic")(Greeter)


def test_unknown_name_raises_component_not_found_with_available_list() -> None:
    registry: Registry[Greeter] = Registry("greeter")
    registry.register("basic")(Greeter)

    with pytest.raises(ComponentNotFoundError, match="basic"):
        registry.get("nope")


def test_names_returns_sorted_registered_keys() -> None:
    registry: Registry[Greeter] = Registry("greeter")
    registry.register("zeta")(Greeter)
    registry.register("alpha")(Greeter)

    assert registry.names() == ["alpha", "zeta"]
