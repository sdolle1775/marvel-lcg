from . import *

# * Luke Cage
def GetAbilities():
    return [*AbilityFactory.GiveKeywordToInPlayWhenApplyThis(Hero, control_by="You", defense=1,
        get_new_value=lambda effect, face: int(bool(set(face.traits) & set(effect.this.traits))))]
