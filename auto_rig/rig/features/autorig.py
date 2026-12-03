

import maya.cmds as cmds
import maya.api.OpenMaya as om
import rig.build.main as build
import rig.build.ctrl as ctrl
import rig.utils.utils as utils


def setup_meshes(meshes):
    result = []
    grp = utils.dag.group("Group", "Mesh")
    for mesh in meshes:
        mesh = utils.dag.parent(mesh, grp)
        for attr in ("t", "r"):
            cmds.setAttr(f"{mesh}.{attr}", lock=True)
        result.append(mesh)
    layer = cmds.createDisplayLayer(result, n="Reference", nr=True)
    cmds.setAttr(f"{layer}.displayType", 2)
    return result


def get_ue5_skeleton():
    jnts = cmds.ls("pelvis", type="joint", l=True)
    if not jnts:
        project = cmds.workspace(q=True, rd=True)
        cmds.file(f"{project}data/ue5_skeleton.fbx", i=True, type="FBX")
        jnt = cmds.ls("pelvis", type="joint", l=True)[0]
    else:
        jnt = jnts[0]
    grp = utils.dag.group("Group", "Skeleton", "DeformJoints")
    jnt = utils.dag.parent(jnt, grp)
    jnts = [jnt] + cmds.listRelatives(jnt, ad=True, type="joint", f=True)
    jnts.sort(key=lambda x: x.count("|"))
    return jnts


def match_skeleton(meshes, jnts):
    positions = {}
    for mesh in meshes:
        mesh_fn = om.MFnMesh(om.MSelectionList().add(mesh).getDagPath(0))
        for i, p in enumerate(mesh_fn.getPoints(om.MSpace.kWorld)):
            positions[f"{mesh}.vtx[{i}]"] = om.MPoint(p)
    axes = "xyz"
    axis = max(axes, key=lambda a: max(getattr(p, a) for p in positions.values())
               - min(getattr(p, a) for p in positions.values()))
    min_value = min(getattr(p, axis) for p in positions.values())
    max_value = max(getattr(p, axis) for p in positions.values())
    mean_axis = "z" if axis == "y" else "y"
    mean_value = sum(
        getattr(p, mean_axis) for p in positions.values()) / len(positions)
    UE5_HEAD_HEIGHT = 162.575
    HEAD_HEIGHT_RATIO = 65 / 72
    scale = (max_value - min_value) * HEAD_HEIGHT_RATIO / UE5_HEAD_HEIGHT
    for jnt in jnts:
        for a in "xyz":
            cmds.setAttr(f"{jnt}.t{a}", cmds.getAttr(f"{jnt}.t{a}") * scale)
    matrix = cmds.xform("pelvis", q=True, ws=True, m=True)
    matrix["xyz".index(mean_axis) + 12] = mean_value
    cmds.xform("pelvis", ws=True, m=matrix)
    if axis == "z":
        cmds.xform("pelvis", ws=True, r=True, ro=(90, 0, 0))
    return scale


def lock_center_joint(jnts, lock=True):
    for jnt in jnts:
        jnt = jnt.split("|")[-1]
        wm = cmds.getAttr(f"{jnt}.worldMatrix[0]")
        if abs(wm[12]) > 1e-2:
            continue
        attr = "tx" if jnt.rsplit("|", 1)[-1] == "pelvis" else "tz"
        cmds.setAttr(f"{jnt}.{attr}", lock=lock)


def orient_skeleton(jnt_groups):
    groups = {}
    for name, jnts in jnt_groups.items():
        if name.startswith("Hand"):
            for i, chain in enumerate(jnts):
                groups[f"{name}_{i}"] = chain
        else:
            groups[name] = jnts
    jnt_groups = dict(sorted(
        groups.items(), key=lambda item: item[1][0].count("|"), reverse=True))
    root_matrices = {}
    for name, jnts in jnt_groups.items():
        if name.startswith("Foot"):
            matrices = [cmds.getAttr(f"{jnt}.worldMatrix[0]") for jnt in jnts]
            positions = [om.MVector(m[12:15]) for m in matrices]
            for i, jnt in enumerate(jnts[:2]):
                wm = matrices[i]
                pos = positions[i]
                other_pos = positions[1 - i]
                old_x = om.MVector(wm[:3]).normal()
                old_y = om.MVector(wm[4:7]).normal()
                direction = (other_pos - pos).normal()
                x_direction = om.MVector(0, -1, 0) if i == 0 else direction
                y_direction = direction if i == 0 else om.MVector(0, -1, 0)
                x_axis = x_direction if x_direction * old_x >= 0 else -x_direction
                y_axis = y_direction if y_direction * old_y >= 0 else -y_direction
                z_axis = (x_axis ^ y_axis).normal()
                if i == 0:
                    y_axis = (z_axis ^ x_axis).normal()
                else:
                    x_axis = (y_axis ^ z_axis).normal()
                matrix = [
                    x_axis.x, x_axis.y, x_axis.z, 0,
                    y_axis.x, y_axis.y, y_axis.z, 0,
                    z_axis.x, z_axis.y, z_axis.z, 0,
                    pos.x, pos.y, pos.z, 1
                ]
                cmds.xform(jnt, ws=True, m=matrix)
        else:
            for i, jnt in enumerate(jnts):
                wm = cmds.getAttr(f"{jnt}.worldMatrix[0]")
                pos = wm[12:15]
                old_x = om.MVector(wm[:3]).normal()
                old_y = om.MVector(wm[4:7]).normal()
                if i == len(jnts) - 1:
                    prev_jnt = jnts[i - 1]
                    prev_wm = cmds.getAttr(f"{prev_jnt}.worldMatrix[0]")
                    direction = (om.MVector(pos) - om.MVector(prev_wm[12:15])).normal()
                else:
                    next_jnt = jnts[i + 1]
                    next_wm = cmds.getAttr(f"{next_jnt}.worldMatrix[0]")
                    direction = (om.MVector(next_wm[12:15]) - om.MVector(pos)).normal()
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
                if i < len(jnts) - 1:
                    cmds.xform(next_jnt, ws=True, m=next_wm)
        root_matrices[name] = cmds.getAttr(f"{jnts[0]}.worldMatrix[0]")
    for name, jnts in reversed(jnt_groups.items()):
        cmds.xform(jnts[0], ws=True, m=root_matrices[name])


def mirror_skeleton(jnt_groups):
    for name, jnts in jnt_groups.items():
        if name.startswith(("Arm", "Leg")):
            cmds.mirrorJoint(jnts[0], myz=True, mb=True, sr=("_r", "_l"))


def get_all_joint(jnt_groups):
    result = {}
    for name, jnts in jnt_groups.items():
        if name.startswith("Hand"):
            result[name] = [jnts, [[jnt.replace("_r", "_l") for jnt in chain] for chain in jnts]]
        else:
            result[name] = [jnts, [jnt.replace("_r", "_l") for jnt in jnts]]
    return result


def build_all_ctrls(jnt_groups):
    deform_jnts = get_all_joint(jnt_groups)
    fk_ctrls, ik_ctrls, ikfk_ctrls, hand_ctrls, curves = {}, {}, {}, {}, {}
    fk_ctrls["root"] = ctrl.create_root()
    for key in deform_jnts:
        if key.startswith("Arm"):
            fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key] = [None, None], [None, None], [None, None]
            fk_ctrls[key][0], ik_ctrls[key][0], ikfk_ctrls[key][0] = build.arm_ctrl(deform_jnts[key][0])
            fk_ctrls[key][1], ik_ctrls[key][1], ikfk_ctrls[key][1] = build.arm_ctrl(deform_jnts[key][1])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ik_ctrls[key][0]+ik_ctrls[key][1])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ikfk_ctrls[key][0]+ikfk_ctrls[key][1])
        if key.startswith("Leg"):
            fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key] = [None, None], [None, None], [None, None]
            fk_ctrls[key][0], ik_ctrls[key][0], ikfk_ctrls[key][0] = build.leg_ctrl(deform_jnts[key][0])
            fk_ctrls[key][1], ik_ctrls[key][1], ikfk_ctrls[key][1] = build.leg_ctrl(deform_jnts[key][1])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ik_ctrls[key][0]+ik_ctrls[key][1])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ikfk_ctrls[key][0]+ikfk_ctrls[key][1])
        if key.startswith("Spine"):
            fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key], curves[key] = [None], [None], [None], [None]
            fk_ctrls[key][0], ik_ctrls[key][0], ikfk_ctrls[key][0], curves[key][0] = build.spine_ctrl(
                deform_jnts[key][0])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ikfk_ctrls[key][0])
            ctrl.setup_space_follow(fk_ctrls["root"][0], ik_ctrls[key][0])
        if key.startswith("Hand"):
            hand_ctrls[key] = [None, None]
            hand_ctrls[key][0] = ctrl.create_hand(deform_jnts[key][0][0])
            hand_ctrls[key][1] = ctrl.create_hand(deform_jnts[key][1][0])
            fk_ctrls[key] = [None, None]
            fk_ctrls[key][0] = build.finger_ctrls(deform_jnts[key][0], key, "r")
            fk_ctrls[key][1] = build.finger_ctrls(deform_jnts[key][1], key, "l")
    return {"fk": fk_ctrls, "ik": ik_ctrls, "ikfk": ikfk_ctrls,
            "hand": hand_ctrls, "curve": curves}


def build_all_driver(jnt_groups, ctrls):
    deform_jnts = get_all_joint(jnt_groups)
    fk_ctrls, ik_ctrls, ikfk_ctrls = ctrls["fk"], ctrls["ik"], ctrls["ikfk"]
    hand_ctrls, curves = ctrls["hand"], ctrls["curve"]
    fk_jnts, ik_jnts, ik_handles = {}, {}, {}
    for key in deform_jnts:
        if key.startswith("Arm"):
            fk_jnts[key], ik_jnts[key] = [None, None], [None, None]
            fk_jnts[key][0], ik_jnts[key][0] = build.arm_driver(
                key, 0, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls)
            fk_jnts[key][1], ik_jnts[key][1] = build.arm_driver(
                key, 1, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls)
        if key.startswith("Leg"):
            fk_jnts[key], ik_jnts[key] = [None, None], [None, None]
            ik_handles[key] = [None, None]
            fk_jnts[key][0], ik_jnts[key][0], ik_handles[key][0] = build.leg_driver(
                key, 0, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls)
            fk_jnts[key][1], ik_jnts[key][1], ik_handles[key][1] = build.leg_driver(
                key, 1, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls)
        if key.startswith("Spine"):
            fk_jnts[key], ik_jnts[key] = [None], [None]
            fk_jnts[key][0], ik_jnts[key][0] = build.spine_driver(
                key, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls, curves)
        if key.startswith("Hand"):
            build.hand_driver(key, 0, deform_jnts, fk_ctrls, hand_ctrls)
            build.hand_driver(key, 1, deform_jnts, fk_ctrls, hand_ctrls)
        if key.startswith("Foot"):
            build.foot_driver(key, 0, ik_jnts, deform_jnts, ik_ctrls, ik_handles)
            build.foot_driver(key, 1, ik_jnts, deform_jnts, ik_ctrls, ik_handles)
