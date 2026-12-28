from .campaign import campaign
from .heart import abilities


def GetAbilities():
    return [campaign(False), *abilities(60, False)]
