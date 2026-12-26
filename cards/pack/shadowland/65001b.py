from .campaign import campaign
from .night import abilities


def GetAbilities():
    return [campaign(True), *abilities(1, True)]
