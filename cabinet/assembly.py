"""Compose the named solids in their STEP and panel-list order."""
from . import carcass, dog_platform, drawers, plumbing, toilet, vehicle
from .model import Cabinet


def build_cabinet(parameters):
    model = Cabinet(parameters)
    carcass.build(model)
    plumbing.add_fronts(model)
    toilet.add_front(model)
    dog_platform.build(model)
    drawers.build(model)
    toilet.add_sled(model)
    plumbing.add_components(model)

    plumbing.cut_water_passage(model)
    vehicle.cut_pillar_notch(model)
    return model
