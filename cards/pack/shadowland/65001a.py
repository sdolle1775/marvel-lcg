from .campaign import campaign
from .night import abilities


def GetAbilities():
    return [campaign(False), *abilities(1, False)]
