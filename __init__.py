from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any, Callable

import unrealsdk
from unrealsdk.unreal import UObject, WrappedStruct, BoundFunction, WeakPointer
from mods_base import hook, Library, build_mod
from unrealsdk.hooks import Type


class GbxAbilityState(IntEnum):
    UNACTIVATED = 0
    DEACTIVATED = 1
    PAUSED = 2
    ACTIVE = 3


@dataclass
class _AbilityEntry:
    block: bool
    on_register: Callable[[UObject], None] | None
    on_unregister: Callable[[UObject], None] | None
    ability: UObject | None = None


@dataclass
class _ActiveEntry:
    ability: WeakPointer


_registry: dict[str, _AbilityEntry] = {}
_active: dict[str, _ActiveEntry] = {}


def register_ability(
    ability_class: str,
    *,
    block: bool = False,
    on_register: Callable[[UObject], None] | None = None,
    on_unregister: Callable[[UObject], None] | None = None,
) -> bool:
    try:
        unrealsdk.find_class(ability_class)
    except ValueError:
        return False

    _registry[ability_class] = _AbilityEntry(
        block=block,
        on_register=on_register,
        on_unregister=on_unregister,
    )
    return True


def unregister_ability(ability_class: str) -> bool:
    if ability_class not in _registry:
        return False
    del _registry[ability_class]
    return True


def get_ability_object(ability_class: str) -> UObject | None:
    entry = _active.get(ability_class)
    return entry.ability() if entry is not None else None


@dataclass
class _StagedEntry:
    block: bool = False
    on_register: Callable[[UObject], None] | None = None
    on_unregister: Callable[[UObject], None] | None = None


_staged: dict[str, _StagedEntry] = {}


def on_ability_register(ability_class: str, *, block: bool = False) -> Callable:
    def decorator(fn: Callable[[UObject], None]) -> Callable[[UObject], None]:
        entry = _staged.setdefault(ability_class, _StagedEntry())
        entry.block = block
        entry.on_register = fn
        return fn
    return decorator


def on_ability_unregister(ability_class: str) -> Callable:
    def decorator(fn: Callable[[UObject], None]) -> Callable[[UObject], None]:
        _staged.setdefault(ability_class, _StagedEntry()).on_unregister = fn
        return fn
    return decorator


def enable_abilities() -> None:
    for class_name, cfg in _staged.items():
        register_ability(
            class_name,
            block=cfg.block,
            on_register=cfg.on_register,
            on_unregister=cfg.on_unregister,
        )


def disable_abilities() -> None:
    for class_name, cfg in _staged.items():
        active = _active.get(class_name)
        ability = active.ability() if active is not None else None
        if ability is not None:
            if cfg.on_unregister is not None:
                try:
                    cfg.on_unregister(ability)
                except Exception as e:
                    print(f"[AbilityManager] on_unregister error during disable for {class_name!r}: {e}")
            if cfg.block:
                ability.DesiredAbilityState = GbxAbilityState.ACTIVE
                ability.AbilityState = GbxAbilityState.ACTIVE
        unregister_ability(class_name)


@hook("/Script/GbxAbilities.GbxAbility:OnRegistered", Type.PRE)
def _on_ability_registered(
    obj: UObject, args: WrappedStruct, ret: Any, func: BoundFunction
) -> None:
    class_name = obj.Class.Name
    _active[class_name] = _ActiveEntry(ability=WeakPointer(obj))

    entry = _registry.get(class_name)
    if entry is None:
        return

    entry.ability = obj

    if entry.block:
        obj.DesiredAbilityState = GbxAbilityState.PAUSED
        obj.AbilityState = GbxAbilityState.PAUSED

    if entry.on_register is not None:
        try:
            entry.on_register(obj)
        except Exception as e:
            print(f"[AbilityManager] on_register error for {class_name!r}: {e}")


@hook("/Script/GbxAbilities.GbxAbility:OnUnregistered", Type.POST)
def _on_ability_unregistered(
    obj: UObject, args: WrappedStruct, ret: Any, func: BoundFunction
) -> None:
    class_name = obj.Class.Name
    _active.pop(class_name, None)

    entry = _registry.get(class_name)
    if entry is None:
        return

    if entry.on_unregister is not None:
        try:
            entry.on_unregister(obj)
        except Exception as e:
            print(f"[AbilityManager] on_unregister error for {class_name!r}: {e}")

    entry.ability = None


mod = build_mod(
    cls=Library,
    hooks=[_on_ability_registered, _on_ability_unregistered],
)
