from . import *

# The Accusation

def GetAbilities() -> Sequence['Ability']:

    def the_accusation_revealed(effect: 'Effect', message: 'Message.WhenCardRevealed') -> None:
        this = effect.this.CastTo(MainScheme)
        Unused(this)

        player = Worlds.GetFirstPlayer(effect)

        # Both previously earned evidence and cards uncovered this game
        # cross out combinations. Never expose the hidden envelope.
        earned = {face.paper.card_id for face in effect.world.area_evidence.Get()}
        if Worlds.IsCampaignSelected(effect, "agents_of_shield"):
            earned.update(face.paper.card_id for face in effect.world.area_removed.GetAll()
                          if Evidence.IsType(face))
        means = player.AskChoosePaper([
            card_id for card_id in ["50185", "50186", "50187"]
            if card_id not in earned
        ])
        motive = player.AskChoosePaper([
            card_id for card_id in ["50188", "50189", "50190"]
            if card_id not in earned
        ])
        opportunity = player.AskChoosePaper([
            card_id for card_id in ["50191", "50192", "50193"]
            if card_id not in earned
        ])
        accused = ImplicatedOfficer(effect, [means, motive, opportunity])

        buff = this.GetBuff(Buff_50168a)
        buff.means = means
        buff.motive = motive
        buff.opportunity = opportunity
        buff.accused = accused

    return [
        AbilityFactory.WhenThisRevealed(
            None,
            the_accusation_revealed
        ),
    ]
