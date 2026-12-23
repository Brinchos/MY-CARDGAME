"""Special powers: unique abilities printed on minion cards."""

from dataclasses import dataclass
from enum import Enum


class Trigger(Enum):
    """When a special power does its thing. The value is the text shown on the card."""

    ON_PLAY = "On play"
    ON_DEATH = "On death"
    PASSIVE = "Passive"


@dataclass(frozen=True)
class Guard:
    """Enemy minions must attack a Guard minion while there is one on the board."""

    @property
    def trigger(self) -> Trigger:
        """Guard works all the time while the minion is on the board."""
        return Trigger.PASSIVE


# All special powers a minion can have. Add new power classes here.
type SpecialPower = Guard
