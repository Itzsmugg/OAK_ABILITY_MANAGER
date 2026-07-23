# ability_manager

A modding library for reacting to abilities as they are granted and removed in Borderlands 3 and Tiny Tina's Wonderlands.

- register a callback against any ability class and it fires the moment that ability is registered or unregistered
- block abilities, if you so chosse, from being enabled on register. allowing only your callbacks to take place
- Look up the live ability object for any tracked class at any time.
- MIT license allows you to bundle the lib into your mod, so players don't need to add extra dependencies

```python
from ability_manager import on_ability_register, on_ability_unregister, enable_abilities


@on_ability_register("Passive_Beastmaster_Bond_1_C", block=True)
def bond_on(ability):
    print(f"bond active: {ability.Name}")


@on_ability_unregister("Passive_Beastmaster_Bond_1_C")
def bond_off(ability):
    print(f"bond gone: {ability.Name}")


enable_abilities()
```
