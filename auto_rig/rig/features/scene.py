

import maya.cmds as cmds
import maya.api.OpenMaya as om
import rig.utils.utils as utils


def select(key=None, sort=True):
    if key == "joint":
        result = cmds.ls(sl=True, l=True, type="joint")
    elif key == "ctrl":
        result = [x for x in cmds.ls(sl=True, l=True, type="transform")
                  if x.split("|")[-1].endswith("Ctrl")]
    else:
        result = cmds.ls(sl=True, l=True)

    if sort and key == "joint":
        result = sorted(result, key=lambda x: x.count("|"))
    return result


class System():

    def undo_chunk(func):
        def wrapper(*args, **kwargs):
            cmds.undoInfo(openChunk=True)
            try:
                return func(*args, **kwargs)
            finally:
                cmds.undoInfo(closeChunk=True)
        return wrapper


def bake_transform(objects):
    for obj in objects:
        utils.transform.to_opm(obj)


def opm_parent(ctrls):
    child, parent = ctrls[0], ctrls[1]
    child_n = child.split("|")[-1]
    child_wm = om.MMatrix(cmds.getAttr(f"{child}.worldMatrix[0]"))
    parent_wim = om.MMatrix(cmds.getAttr(f"{parent}.worldInverseMatrix[0]"))
    child_lm = child_wm * parent_wim
    mm = cmds.createNode("multMatrix", name=f"{child_n}_Mm")
    cmds.setAttr(f"{mm}.matrixIn[0]", child_lm, type="matrix")
    cmds.connectAttr(f"{parent}.worldMatrix[0]", f"{mm}.matrixIn[1]")
    cmds.connectAttr(f"{mm}.matrixSum", f"{child}.offsetParentMatrix")


def reload_scene():
    scene = cmds.file(query=True, sceneName=True)
    cmds.file(scene, open=True, force=True)
