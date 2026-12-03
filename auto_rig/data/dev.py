

import importlib
import inspect

import data.main as data_main
import rig.main as rig_main
import ui.main as ui_main

from rig.build import ctrl
from rig.build import driver
from rig.build import main as build_main
from rig import build_old
from rig.features import autorig
from rig.features import scene
from rig.features import skin_weight
from rig.features import joint
from rig.features import ctrl as ctrl_main

import rig.utils.utils as utils
from rig.utils import ctrl_shape


MODULES = [
    utils,
    data_main,
    ctrl_shape,

    autorig,
    scene,
    skin_weight,
    joint,
    ctrl_main,

    build_main,
    ctrl,
    driver,
    build_old,

    rig_main,
    ui_main,
]


def clean_reload(module):
    for name, obj in list(vars(module).items()):

        if (
            (inspect.isfunction(obj) or inspect.isclass(obj))
            and getattr(obj, "__module__", None) == module.__name__
        ):
            delattr(module, name)

    return importlib.reload(module)


def reload_all():
    for module in MODULES:
        clean_reload(module)
