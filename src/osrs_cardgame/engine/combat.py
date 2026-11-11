"""Combat: minions attacking enemy minions or heroes."""

from osrs_cardgame.engine.heroes import Hero
from osrs_cardgame.engine.minion import Minion
from osrs_cardgame.engine.player import IllegalPlayError


def attack(attacker: Minion, target: Minion | Hero) -> None:
    """Let `attacker` attack `target` and use up its attack for this turn.

    A minion target hits back at the same time; a hero does not.
    Dead minions are not removed here, that is up to the caller.
    Raises IllegalPlayError if the attacker cannot attack right now.
    """
    if not attacker.can_attack:
        raise IllegalPlayError(f"{attacker.name} cannot attack right now")

    # Attack values never change from damage, so this order still counts as
    # "at the same time": both minions deal their full attack.
    target.take_damage(attacker.attack)
    if isinstance(target, Minion):
        attacker.take_damage(target.attack)

    attacker.can_attack = False
