

import maya.cmds as cmds
import maya.api.OpenMaya as om
import rig.utils.utils as utils


def flip_orient(jnts):
    for jnt in jnts:
        children = cmds.listRelatives(jnt, c=True, type="joint", f=True) or []
        matrices = {child: cmds.xform(child, q=True, ws=True, m=True)
                    for child in children}
        wm = cmds.getAttr(f"{jnt}.worldMatrix[0]")
        matrix = [
            -wm[0], -wm[1], -wm[2], 0,
            wm[4], wm[5], wm[6], 0,
            -wm[8], -wm[9], -wm[10], 0,
            wm[12], wm[13], wm[14], 1,
        ]
        cmds.xform(jnt, ws=True, m=matrix)
        for child, matrix in matrices.items():
            cmds.xform(child, ws=True, m=matrix)


def orient_joint(jnts):
    for i, jnt in enumerate(jnts[:-1]):
        children = cmds.listRelatives(jnt, c=True, type="joint", f=True) or []
        matrices = {child: cmds.xform(child, q=True, ws=True, m=True) for child in children}
        wm = cmds.getAttr(f"{jnt}.worldMatrix[0]")
        next_wm = cmds.getAttr(f"{jnts[i + 1]}.worldMatrix[0]")
        pos = wm[12:15]
        direction = (om.MVector(next_wm[12:15]) - om.MVector(pos)).normal()
        old_x = om.MVector(wm[:3]).normal()
        old_y = om.MVector(wm[4:7]).normal()
        x_axis = direction if old_x * direction >= 0 else -direction
        y_axis = (old_y - x_axis * (old_y * x_axis)).normal()
        z_axis = (x_axis ^ y_axis).normal()
        y_axis = (z_axis ^ x_axis).normal()
        matrix = [
            x_axis.x, x_axis.y, x_axis.z, 0,
            y_axis.x, y_axis.y, y_axis.z, 0,
            z_axis.x, z_axis.y, z_axis.z, 0,
            pos[0], pos[1], pos[2], 1
        ]
        cmds.xform(jnt, ws=True, m=matrix)
        for child, matrix in matrices.items():
            cmds.xform(child, ws=True, m=matrix)


def create_corrective_joints(jnt):
    jnt = jnt[0]
    name = jnt.split("|")[-1].split("_")
    root_jnt, fwd_jnt, bck_jnt, in_jnt, out_jnt = [
        cmds.createNode("joint", n=f"{name[0]}_{x}_{name[-1]}")
        for x in ("correctiveRoot", "fwd", "bck", "in", "out")
    ]
    root_jnt = utils.dag.parent(root_jnt, jnt)
    fwd_jnt, bck_jnt, in_jnt, out_jnt = [
        utils.dag.parent(child, root_jnt)
        for child in (fwd_jnt, bck_jnt, in_jnt, out_jnt)
    ]
    cmds.matchTransform(root_jnt, jnt)
    utils.transform.to_opm(root_jnt)
    tx = cmds.getAttr(f"{jnt}.tx") / 10
    if name[0].startswith(("thigh", "calf", "foot", "ball")):
        cmds.setAttr(f"{fwd_jnt}.ty", tx), cmds.setAttr(f"{bck_jnt}.ty", -tx)
        cmds.setAttr(f"{fwd_jnt}.rx", 90), cmds.setAttr(f"{bck_jnt}.rx", -90)
        cmds.setAttr(f"{in_jnt}.tz", -tx), cmds.setAttr(f"{out_jnt}.tz", tx)
        cmds.setAttr(f"{in_jnt}.rx", 0), cmds.setAttr(f"{out_jnt}.rx", 180)
    elif name[0].startswith(("upperarm", "lowerarm", "hand")):
        cmds.setAttr(f"{fwd_jnt}.ty", -tx), cmds.setAttr(f"{bck_jnt}.ty", tx)
        cmds.setAttr(f"{fwd_jnt}.rx", 90), cmds.setAttr(f"{bck_jnt}.rx", -90)
        cmds.setAttr(f"{in_jnt}.tz", -tx), cmds.setAttr(f"{out_jnt}.tz", tx)
        cmds.setAttr(f"{in_jnt}.rx", 180), cmds.setAttr(f"{out_jnt}.rx", 0)
    for child in (root_jnt, fwd_jnt, bck_jnt, in_jnt, out_jnt):
        cmds.setAttr(f"{child}.displayLocalAxis", 1)
    root_ctrl = cmds.ls("RootCtrl", l=True)[0]
    hold = cmds.createNode("holdMatrix", n=f"{name[0]}{name[1]}_RootHm")
    mult = cmds.createNode("multMatrix", n=f"{name[0]}{name[1]}_RootMm")
    wm = cmds.getAttr(f"{root_jnt}.worldMatrix[0]")
    cmds.setAttr(f"{mult}.matrixIn[0]", wm, type="matrix")
    cmds.connectAttr(f"{root_ctrl}.worldInverseMatrix[0]", f"{mult}.matrixIn[1]")
    cmds.connectAttr(f"{mult}.matrixSum", f"{hold}.inMatrix")


def set_corrective_joints(jnt):
    root_jnt = cmds.listRelatives(jnt, parent=True, fullPath=True)
    name = root_jnt.split("|")[-1].split("_")

    inv = cmds.createNode("inverseMatrix", n=f"{name[0]}{name[1]}_RootInv")
    cmds.connectAttr(f"{hold}.outMatrix", f"{inv}.inputMatrix")
    mult = cmds.createNode("multMatrix", n=f"{name[0]}{name[1]}_RootMm")
    cmds.connectAttr(f"{root_jnt}.worldMatrix[0]", f"{mult}.matrixIn[0]")
    cmds.connectAttr(f"{inv}.outputMatrix", f"{mult}.matrixIn[1]")
    dec = cmds.createNode("decomposeMatrix", n=f"{name[0]}{name[1]}_RootDm")
    cmds.connectAttr(f"{mult}.matrixSum", f"{dec}.inputMatrix")
    cmds.connectAttr(f"{root_jnt}.rotateOrder", f"{dec}.inputRotateOrder")

    sr = cmds.createNode("setRange", n=f"{name[0]}{name[1]}_RootSr")
    cmds.setAttr(f"{sr}.oldMinX", 0)
    cmds.setAttr(f"{sr}.oldMaxX", 90)
    cmds.setAttr(f"{sr}.minX", 0)
    cmds.setAttr(f"{sr}.maxX", 1)
    cmds.connectAttr(f"{dec}.outputRotateX", f"{sr}.valueX")

    clamp = cmds.createNode("clamp", n=f"{name[0]}{name[1]}_RootClamp")
    cmds.setAttr(f"{clamp}.minR", 0)
    cmds.setAttr(f"{clamp}.maxR", 1)
    cmds.connectAttr(f"{sr}.outValueX", f"{clamp}.inputR")


def rebuild_twist_skeleton(schema):
    jnt = cmds.ls("pelvis", type="joint", l=True)[0]
    jnts = [jnt] + cmds.listRelatives(jnt, ad=True, type="joint", f=True)
    jnt_map = {jnt.rsplit("|", 1)[-1]: jnt for jnt in jnts}
    for chain in schema.values():
        for index, (base, next_base) in enumerate(zip(chain[:-1], chain[1:])):
            jnt = jnt_map[f"{base}_r"]
            next_jnt = jnt_map[f"{next_base}_r"]
            tx = cmds.getAttr(f"{next_jnt}.tx")
            for ratio, i in zip((1, 2), ((1, 2) if index % 2 == 0 else (2, 1))):
                name = f"{base}_twist_0{i}_r"
                twist = cmds.createNode("joint", n=name, p=jnt)
                cmds.setAttr(f"{twist}.tx", tx * ratio / 3)


def rename(jnts, key=None):
    name = jnts[0].split("|")[-1].split("_")
    root_n = "_".join(name[:-2] if name[-1] in ("l", "r") else name[:-1])
    suffix = name[-1] if name[-1] in ("l", "r") else None
    key = None if key == suffix else key
    suffix = f"_{key}" if key else ""
    jnts.sort(key=lambda x: x.count("|"), reverse=True)
    for i, jnt in enumerate(jnts):
        index = len(jnts) - i
        cmds.rename(jnt, f"{root_n}_{index:02d}{suffix}")
