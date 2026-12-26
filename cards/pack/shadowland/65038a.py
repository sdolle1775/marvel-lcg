from .campaign import campaign
from .labyrinth import abilities


def GetAbilities():
    return [campaign(False), *abilities(38, False)]
