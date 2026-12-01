import pytest
from pydantic import ValidationError

from soccer_hub_domain import DomainModel


class Team(DomainModel):
    name: str


def test_rejects_fields_outside_the_contract() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        Team.model_validate({"name": "Arsenal", "nickname": "Gunners"})


def test_instances_are_immutable() -> None:
    team = Team(name="Arsenal")
    with pytest.raises(ValidationError, match="frozen_instance"):
        team.name = "Chelsea"  # pyright: ignore[reportAttributeAccessIssue]
