from .campaign import campaign
from .labyrinth import abilities


def GetAbilities():
    return [campaign(True), *abilities(38, True)]
