from unrealsdk.unreal import UObject

from ability_manager import (
    register_ability,
    on_ability_register,
    on_ability_unregister,
    enable_abilities,
    get_ability_object,
)


def _bond_on(ability: UObject) -> None:
    print(f"bond skill active: {ability.Name} state={ability.AbilityState}")


def _bond_off(ability: UObject) -> None:
    print(f"bond skill gone: {ability.Name}")


register_ability(
    "Passive_Beastmaster_Bond_1_C",
    on_register=_bond_on,
    on_unregister=_bond_off,
)


@on_ability_register("Passive_Beastmaster_HitAndRun_1_C", block=True)
def _hitrun_on(ability: UObject) -> None:
    print("hit and run registered and paused")


@on_ability_unregister("Passive_Beastmaster_HitAndRun_1_C")
def _hitrun_off(ability: UObject) -> None:
    print("hit and run unregistered")


enable_abilities()

live = get_ability_object("Passive_Beastmaster_Bond_1_C")
print("currently active:", live.Name if live else None)
