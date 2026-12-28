from .campaign import campaign
from .heart import abilities


def GetAbilities():
    return [campaign(True), *abilities(60, True)]
