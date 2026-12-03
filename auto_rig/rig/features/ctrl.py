

import maya.cmds as cmds
import maya.api.OpenMaya as om


def mirror_ctrl(ctrl):
    source_ctrl = cmds.ls(ctrl, long=True)[0]
    if "_l_" in source_ctrl:
        target_ctrl = source_ctrl.replace("_l_", "_r_")
    else:
        target_ctrl = source_ctrl.replace("_r_", "_l_")
    source_path = om.MSelectionList().add(source_ctrl).getDagPath(0)
    target_path = om.MSelectionList().add(target_ctrl).getDagPath(0)
    source_wm = source_path.inclusiveMatrix()
    target_wim = target_path.inclusiveMatrixInverse()
    mirror_m = om.MMatrix((-1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
    matrix = source_wm * mirror_m * target_wim
    cmds.delete(cmds.listRelatives(target_ctrl, s=True, ni=True, f=True) or [])
    temp = cmds.duplicate(source_ctrl, rr=True)[0]
    temp_shapes = cmds.listRelatives(temp, s=True, ni=True, f=True) or []
    for temp_shape in temp_shapes:
        points = cmds.getAttr(f"{temp_shape}.cv[*]")
        for i, p in enumerate(points):
            point = om.MPoint(*p) * matrix
            cmds.xform(f"{temp_shape}.cv[{i}]", os=True, t=(point.x, point.y, point.z))
        cmds.parent(temp_shape, target_ctrl, r=True, s=True)
    cmds.delete(temp)
    cmds.select(clear=True)


def setup_space_follow(ctrls):
    source, targets = ctrls[0], ctrls[1:]
    source_name = source.split("|")[-1].replace("_", "")
    source_wim = om.MMatrix(cmds.getAttr(f"{source}.worldInverseMatrix[0]"))
    for target in targets:
        name = target.split("|")[-1]
        target_wm = om.MMatrix(cmds.getAttr(f"{target}.worldMatrix[0]"))
        local_matrix = target_wm * source_wim
        if not cmds.attributeQuery("Space", node=target, exists=True):
            cmds.addAttr(target, ln="Space", at="enum", en="World", k=True)
            choice = cmds.createNode("choice", n=f"{name}_SpaceChoice")
            world_hm = cmds.createNode("holdMatrix", n=f"{name}_WorldHm")
            cmds.setAttr(f"{world_hm}.inMatrix", target_wm, type="matrix")
            cmds.connectAttr(f"{world_hm}.outMatrix", f"{choice}.input[0]")
            cmds.connectAttr(f"{target}.Space", f"{choice}.selector")
            cmds.connectAttr(f"{choice}.output", f"{target}.offsetParentMatrix")
        else:
            choice = cmds.ls(f"{name}_SpaceChoice", type="choice")[0]
        enum_names = cmds.attributeQuery("Space", node=target, listEnum=True)[0].split(":")
        if source_name in enum_names:
            continue
        index = len(enum_names)
        enum_names.append(source_name)
        cmds.addAttr(f"{target}.Space", e=True, en=":".join(enum_names))
        mm = cmds.createNode("multMatrix", n=f"{name}_{source_name}_SpaceFollowMm")
        cmds.setAttr(f"{mm}.matrixIn[0]", local_matrix, type="matrix")
        cmds.connectAttr(f"{source}.worldMatrix[0]", f"{mm}.matrixIn[1]")
        cmds.connectAttr(f"{mm}.matrixSum", f"{choice}.input[{index}]")
        cmds.setAttr(f"{target}.Space", index)


def create_cube(data):
    idx = data["color"]["cyan"]
    points = data["cube"]
    curves = [cmds.curve(d=1, p=curve) for curve in points]
    ctrl = cmds.rename(curves[0], "cube_ctrl")
    for curve in curves[1:]:
        shape = cmds.listRelatives(curve, s=True, f=True)[0]
        cmds.parent(shape, ctrl, s=True, r=True)
        cmds.delete(curve)
    for shape in cmds.listRelatives(ctrl, s=True, f=True):
        cmds.setAttr(shape + ".overrideEnabled", 1)
        cmds.setAttr(shape + ".overrideColor", idx)
    return f"|{ctrl}"


def set_color(data, ctrls, key):
    for ctrl in ctrls:
        idx = data["color"][key]
        for shape in cmds.listRelatives(ctrl, s=True, f=True):
            cmds.setAttr(shape + ".overrideColor", idx)
