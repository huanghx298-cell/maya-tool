

import maya.cmds as cmds
import maya.api.OpenMaya as om
import rig.utils.ctrl_shape as ctrl_shape
import rig.utils.utils as utils


def create_fk(jnts, part, group=None):
    grp = utils.dag.group("Group", "Controls", "FkSystem", group)
    fk_ctrls = []
    for jnt in jnts:
        fk_ctrl = ctrl_shape.fk(part, f"{jnt.split('|')[-1]}_FkCtrl", grp)
        matrix = cmds.getAttr(f"{jnt}.worldMatrix[0]")
        cmds.setAttr(f"{fk_ctrl}.offsetParentMatrix", matrix, type="matrix")
        fk_ctrls.append(fk_ctrl)
    return fk_ctrls


def create_ik(jnts, group=None):
    grp = utils.dag.group("Group", "Controls", "IkSystem", group)
    pole_ctrl = ctrl_shape.ik("pole", f"{jnts[1].split('|')[-1]}_PoleCtrl", grp)
    ik_ctrl = ctrl_shape.ik("cube", f"{jnts[2].split('|')[-1]}_IkCtrl", grp)
    p0 = om.MVector(cmds.getAttr(f"{jnts[0]}.worldMatrix[0]")[12:15])
    p1 = om.MVector(cmds.getAttr(f"{jnts[1]}.worldMatrix[0]")[12:15])
    p2 = om.MVector(cmds.getAttr(f"{jnts[2]}.worldMatrix[0]")[12:15])
    mid = (p0 + p2) * 0.5
    direction = (p1 - mid).normal()
    pole_pos = p1 + direction * (p2 - p0).length() * 0.5
    pole_m = om.MMatrix((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, pole_pos.x, pole_pos.y, pole_pos.z, 1))
    ik_m = om.MMatrix(cmds.getAttr(f"{jnts[2]}.worldMatrix[0]"))
    cmds.setAttr(f"{pole_ctrl}.offsetParentMatrix", pole_m, type="matrix")
    cmds.setAttr(f"{ik_ctrl}.offsetParentMatrix", ik_m, type="matrix")
    return [pole_ctrl, ik_ctrl]


def create_clavicle(jnts):
    grp = utils.dag.group("Group", "Controls", "FkSystem")
    cla_jnt, upp_jnt = jnts[0], jnts[1]
    cla_pos = om.MVector(cmds.getAttr(f"{cla_jnt}.worldMatrix[0]")[12:15])
    upp_pos = om.MVector(cmds.getAttr(f"{upp_jnt}.worldMatrix[0]")[12:15])
    distance = (upp_pos - cla_pos).length()
    h_offset = distance * 0.5
    v_offset = distance * 0.2
    clavicle_ctrl = ctrl_shape.clavicle(n=f"{cla_jnt.split('|')[-1]}_FkCtrl", p=grp)
    if cla_pos.x < 0:
        cmds.rotate(-180, 0, 0, clavicle_ctrl, relative=True, objectSpace=True)
        cmds.makeIdentity(clavicle_ctrl, apply=True, rotate=True)
        cmds.move(-h_offset, 0, -v_offset, f"{clavicle_ctrl}.cv[*]", r=True, os=True)
    else:
        cmds.move(h_offset, 0, v_offset, f"{clavicle_ctrl}.cv[*]", r=True, os=True)
    matrix = cmds.getAttr(f"{cla_jnt}.worldMatrix[0]")
    cmds.setAttr(f"{clavicle_ctrl}.offsetParentMatrix", matrix, type="matrix")
    return [clavicle_ctrl]


def create_ikfk(jnts):
    grp = utils.dag.group("Group", "Controls", "IkfkSystem")
    ikfk_ctrl = ctrl_shape.ikfk(f"{jnts[0].split('|')[-1]}_IkfkCtrl", grp)
    cmds.addAttr(ikfk_ctrl, ln="IKFKBlend", at="double", min=0, max=10, dv=0, k=True)
    p0 = om.MVector(cmds.getAttr(f"{jnts[0]}.worldMatrix[0]")[12:15])
    p1 = om.MVector(cmds.getAttr(f"{jnts[1]}.worldMatrix[0]")[12:15])
    distance = (p1 - p0).length()
    p0.x += distance * 3.5 if abs(p0.x) < 0.001 else distance * 0.35 * (1 if p0.x > 0 else -1)
    matrix = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, p0.x, p0.y, p0.z, 1]
    cmds.setAttr(f"{ikfk_ctrl}.offsetParentMatrix", matrix, type="matrix")
    return [ikfk_ctrl]


def create_ik_spline(jnts, group=None, count=3):
    ik_grp = utils.dag.group("Group", "Controls", "IkSystem", group)
    cv_grp = utils.dag.group("Group", "DrivingSystem", "SplineDriver")
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    offset_grp = utils.dag.group("Group", "DrivingSystem", "OffsetGrp")
    name = jnts[0].rsplit("|", 1)[-1]
    points = [cmds.xform(jnt, q=True, ws=True, t=True) for jnt in jnts]
    cv = cmds.curve(ep=points, d=3, n=f"{name}_IkEpCrv")
    cv = utils.dag.parent(cv, cv_grp)
    ctrls, ctrls_u = [], []
    for i in range(count):
        ik_ctrl = ctrl_shape.ik("spline", f"{name}{i:02d}_IkCtrl", ik_grp)
        u = i / (count - 1)
        matrix = utils.transform.curve_matrix(cv, u)
        cmds.xform(ik_ctrl, ws=True, m=matrix)
        utils.transform.to_opm(ik_ctrl)
        ctrls.append(ik_ctrl)
        ctrls_u.append(u)
    return [cv], ctrls
    for ctrl, u in zip(ctrls[1:-1], ctrls_u[1:-1]):
        name = ctrl.rsplit("|", 1)[-1]
        offset = cmds.group(em=True, n=f"{name}_OffsetGrp", p=offset_grp)
        matrix = cmds.getAttr(f"{ctrl}.offsetParentMatrix")
        cmds.setAttr(f"{offset}.offsetParentMatrix", matrix, type="matrix")
        con = cmds.parentConstraint(ctrls[0], ctrls[-1], offset, mo=True)[0]
        weights = cmds.parentConstraint(con, q=True, wal=True)
        cmds.setAttr(f"{con}.{weights[0]}", 1.0 - u)
        cmds.setAttr(f"{con}.{weights[1]}", u)
        cmds.parent(con, con_grp)
        cmds.connectAttr(f"{offset}.worldMatrix[0]", f"{ctrl}.offsetParentMatrix")


def create_hand(jnts, group=None):
    jnt1 = cmds.listRelatives(jnts[0], p=True, f=True)[0]
    jnt0 = cmds.listRelatives(jnt1, p=True, f=True)[0]
    name = jnt1.split("|")[-1]
    grp = utils.dag.group("Group", "Controls", "FkSystem", group)
    hand_ctrl = ctrl_shape.sphere(f"{name}_SpreadCurlCtrl", grp)
    m0 = om.MMatrix(cmds.getAttr(f"{jnt0}.worldMatrix[0]"))
    m1 = om.MMatrix(cmds.getAttr(f"{jnt1}.worldMatrix[0]"))
    p0 = om.MTransformationMatrix(m0).translation(om.MSpace.kWorld)
    p1 = om.MTransformationMatrix(m1).translation(om.MSpace.kWorld)
    y_axis = om.MVector(m1[4], m1[5], m1[6]).normal()
    y_axis *= 1 if y_axis.y >= 0 else -1
    matrix = om.MTransformationMatrix(m1)
    matrix.setTranslation(p0 + (p1 - p0) * 1.5 + y_axis * (p1 - p0).length() * 0.3, om.MSpace.kWorld)
    cmds.setAttr(f"{hand_ctrl}.offsetParentMatrix", matrix.asMatrix(), type="matrix")
    return [hand_ctrl]


def create_root():
    grp = utils.dag.group("Group", "Controls", "RootSystem")
    fk_ctrl = ctrl_shape.fk("root", "RootCtrl", grp)
    cmds.rotate(0, 0, 90, fk_ctrl, r=True, os=True)
    cmds.makeIdentity(fk_ctrl, apply=True, r=True)
    return [fk_ctrl]


def setup_fk_chain(ctrls):
    new_ctrls = [ctrls[0]]
    for ctrl in ctrls[1:]:
        ctrl = utils.dag.parent(ctrl, new_ctrls[-1])
        utils.transform.to_opm(ctrl)
        new_ctrls.append(ctrl)
    return new_ctrls


def setup_ikfk_visibility(fk_ctrls, ik_ctrls, ikfk_ctrl):
    name = ikfk_ctrl.rsplit("|", 1)[-1].removesuffix("_IkfkCtrl")
    md = cmds.createNode("multiplyDivide", n=f"{name}_IkfkMd")
    rev = cmds.createNode("reverse", n=f"{name}_IkfkRev")
    cmds.setAttr(f"{md}.input2X", 0.1)
    cmds.connectAttr(f"{ikfk_ctrl}.IKFKBlend", f"{md}.input1X")
    cmds.connectAttr(f"{md}.outputX", f"{rev}.inputX")
    for ctrl in fk_ctrls:
        cmds.connectAttr(f"{md}.outputX", f"{ctrl}.visibility")
    for ctrl in ik_ctrls:
        cmds.connectAttr(f"{rev}.outputX", f"{ctrl}.visibility")


def setup_ik_shape(ctrl, jnts, expand_only=True):
    ctrl_path = om.MSelectionList().add(ctrl).getDagPath(0)
    ctrl_wim = ctrl_path.inclusiveMatrixInverse()
    shape_paths = []
    for i in range(ctrl_path.childCount()):
        child = ctrl_path.child(i)
        shape_path = om.MDagPath(ctrl_path)
        shape_path.push(child)
        shape_paths.append(shape_path)
    jnt_lps = []
    for jnt in jnts:
        m = om.MSelectionList().add(jnt).getDagPath(0).inclusiveMatrix()
        p = om.MPoint(m[12], m[13], m[14]) * ctrl_wim
        jnt_lps.append(p)
    all_lps = []
    for shape_path in shape_paths:
        fn_curve = om.MFnNurbsCurve(shape_path)
        lps = fn_curve.cvPositions(om.MSpace.kObject)
        all_lps.extend(om.MPoint(p.x, p.y, p.z) for p in lps)
    if expand_only:
        min_x = min(min(p.x for p in jnt_lps), min(p.x for p in all_lps))
        max_x = max(max(p.x for p in jnt_lps), max(p.x for p in all_lps))
        min_y = min(min(p.y for p in jnt_lps), min(p.y for p in all_lps))
        max_y = max(max(p.y for p in jnt_lps), max(p.y for p in all_lps))
        min_z = min(min(p.z for p in jnt_lps), min(p.z for p in all_lps))
        max_z = max(max(p.z for p in jnt_lps), max(p.z for p in all_lps))
    else:
        min_x, max_x = min(p.x for p in jnt_lps), max(p.x for p in jnt_lps)
        min_y, max_y = min(p.y for p in jnt_lps), max(p.y for p in jnt_lps)
        min_z, max_z = min(p.z for p in jnt_lps), max(p.z for p in jnt_lps)
    ofs_x = (max_x - min_x) * 0.1
    ofs_y = (max_y - min_y) * 0.1
    ofs_z = (max_z - min_z) * 0.1
    min_x, max_x = min_x - ofs_x, max_x + ofs_x
    min_y, max_y = min_y - ofs_y, max_y + ofs_y
    min_z, max_z = min_z - ofs_z, max_z + ofs_z
    for shape_path in shape_paths:
        fn_curve = om.MFnNurbsCurve(shape_path)
        lps = fn_curve.cvPositions(om.MSpace.kObject)
        for i, p in enumerate(lps):
            x = max_x if p.x > 0 else min_x
            y = max_y if p.y > 0 else min_y
            z = max_z if p.z > 0 else min_z
            lps[i] = om.MPoint(x, y, z)
        fn_curve.setCVPositions(lps, om.MSpace.kObject)
        fn_curve.updateCurve()


def setup_space_follow(source, targets):
    source_name = source.split("|")[-1]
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


def lock_transform(ctrls, lock=True):
    for ctrl in ctrls:
        for attr in ("tx", "ty", "tz", "rx", "ry", "rz"):
            cmds.setAttr(f"{ctrl}.{attr}", lock=lock)
