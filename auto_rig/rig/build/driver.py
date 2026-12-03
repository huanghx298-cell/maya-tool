

import maya.cmds as cmds
import maya.api.OpenMaya as om
import rig.utils.utils as utils


def duplicate_skeleton(jnts, suffix):
    parent = utils.dag.group("Group", "Skeleton", f"{suffix}Joints")
    cmds.hide(parent)
    suffix_jnts = []
    for jnt in jnts:
        suffix_jnt = cmds.createNode("joint", n=f"{jnt.split('|')[-1]}_{suffix}Jnt")
        suffix_jnt = utils.dag.parent(suffix_jnt, parent)
        cmds.matchTransform(suffix_jnt, jnt)
        utils.transform.to_opm(suffix_jnt)
        suffix_jnts.append(suffix_jnt)
        parent = suffix_jnt
    return suffix_jnts


def setup_fk_joint(fk_ctrls, jnts):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    for ctrl, jnt in zip(fk_ctrls, jnts):
        con = cmds.parentConstraint(ctrl, jnt)[0]
        utils.dag.parent(con, con_grp)


def setup_ik_joint(ik_ctrls, jnts):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    offset_grp = utils.dag.group("Group", "DrivingSystem", "OffsetGrp")
    grp = utils.dag.group("Group", "DrivingSystem", "IkHandle")
    pole_ctrl, ik_ctrl = ik_ctrls
    start_jnt, mid_jnt, end_jnt = jnts
    ik_handle = cmds.ikHandle(
        sj=start_jnt, ee=end_jnt, sol="ikRPsolver",
        n=f"{end_jnt.split('|')[-1].lower().replace('_', '')}_Ikh")[0]
    pole_con = cmds.poleVectorConstraint(pole_ctrl, ik_handle)[0]
    cmds.parent(ik_handle, grp)
    cmds.connectAttr(f"{ik_ctrl}.worldMatrix[0]", f"{ik_handle}.offsetParentMatrix")
    cmds.setAttr(f"{ik_handle}.translate", 0, 0, 0, type="double3")
    ik_name = ik_ctrl.split("|")[-1].lower().replace("_", "")
    # ik_offset = cmds.group(em=True, n=f"{ik_name}_OffsetGrp", p=offset_grp)
    end_wm = om.MMatrix(cmds.getAttr(f"{end_jnt}.worldMatrix[0]"))
    ik_inv = om.MMatrix(cmds.getAttr(f"{ik_ctrl}.worldInverseMatrix[0]"))
    local_m = end_wm * ik_inv
    mm = cmds.createNode("multMatrix", n=f"{ik_ctrl.split('|')[-1]}_OffsetMm")
    cmds.setAttr(f"{mm}.matrixIn[0]", local_m, type="matrix")
    cmds.connectAttr(f"{ik_ctrl}.worldMatrix[0]", f"{mm}.matrixIn[1]")
    # cmds.connectAttr(f"{mm}.matrixSum", f"{ik_offset}.offsetParentMatrix")
    con = cmds.orientConstraint(ik_ctrl, end_jnt)[0]
    utils.dag.parent(con, con_grp)
    utils.dag.parent(pole_con, con_grp)
    return ik_handle


def setup_spline_ik_curve_driver_joint(curve, ik_ctrls, jnts):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    grp = utils.dag.group("Group", "DrivingSystem", "SplineDriver")
    curve_fn = om.MFnNurbsCurve(om.MSelectionList().add(curve).getDagPath(0))
    driver_jnts, locs, locs_u = [], [], []
    for jnt in jnts:
        name = jnt.split("|")[-1].lower().replace("_", "")
        driver_jnt = cmds.createNode("joint", n=f"{name}_DriverJnt")
        driver_jnt = utils.dag.parent(driver_jnt, grp)
        driver_jnts.append(driver_jnt)
    for jnt, driver_jnt in zip(jnts[1:-1], driver_jnts[1:-1]):
        name = jnt.split("|")[-1].lower().replace("_", "")
        u = curve_fn.closestPoint(om.MPoint(cmds.xform(
            jnt, q=True, ws=True, t=True)), space=om.MSpace.kWorld)[1]
        mp = cmds.createNode("motionPath", n=f"{name}_SplineMp")
        cmds.connectAttr(f"{curve}.worldSpace[0]", f"{mp}.geometryPath")
        cmds.connectAttr(f"{mp}.allCoordinates", f"{driver_jnt}.translate")
        cmds.setAttr(f"{mp}.uValue", u)
        loc = cmds.spaceLocator(n=f"{name}_SplineUpLoc")[0]
        matrix = om.MMatrix(cmds.getAttr(f"{jnt}.worldMatrix[0]"))
        cmds.setAttr(f"{loc}.offsetParentMatrix", matrix, type="matrix")
        loc = utils.dag.parent(loc, grp)
        locs.append(loc)
        locs_u.append(u)
    ctrl_jnts, ctrls_u = [], []
    for ctrl in ik_ctrls:
        name = ctrl.split("|")[-1].lower().replace("_", "")
        ctrl_jnt = cmds.createNode("joint", n=f"{name}_CtrlJnt")
        cmds.connectAttr(f"{ctrl}.worldMatrix[0]", f"{ctrl_jnt}.offsetParentMatrix")
        u = curve_fn.closestPoint(om.MPoint(cmds.xform(
            ctrl, q=True, ws=True, t=True)), space=om.MSpace.kWorld)[1]
        ctrl_jnt = utils.dag.parent(ctrl_jnt, grp)
        ctrl_jnts.append(ctrl_jnt)
        ctrls_u.append(u)
    cmds.skinCluster(ctrl_jnts, curve, tsb=True, n=f"{jnts[0].split('|')[-1]}_SplineSkin")
    constraints = []
    for loc, u in zip(locs, locs_u):
        for i in range(len(ctrls_u) - 1):
            left_u, right_u = ctrls_u[i], ctrls_u[i + 1]
            if left_u <= u <= right_u:
                ratio = (u - left_u) / (right_u - left_u)
                constraints.append({
                    "target": loc,
                    "left_ctrl": ik_ctrls[i], "right_ctrl": ik_ctrls[i + 1],
                    "left_weight": 1.0 - ratio, "right_weight": ratio, })
                break
    for i in range(1, len(driver_jnts) - 1):
        aim_con = cmds.aimConstraint(
            driver_jnts[i + 1], driver_jnts[i], aimVector=(1, 0, 0),
            upVector=(0, 1, 0), worldUpType="objectrotation",
            worldUpObject=locs[i - 1])[0]
        utils.dag.parent(aim_con, con_grp)
    for jnt, driver_jnt, ctrl in ((jnts[0], driver_jnts[0], ik_ctrls[0]),
                                  (jnts[-1], driver_jnts[-1], ik_ctrls[-1])):
        matrix = om.MMatrix(cmds.getAttr(f"{jnt}.worldMatrix[0]"))
        ctrl_inv_matrix = om.MMatrix(cmds.getAttr(f"{ctrl}.worldInverseMatrix[0]"))
        offset_matrix = matrix * ctrl_inv_matrix
        mm = cmds.createNode("multMatrix", n=f"{driver_jnt.split('|')[-1]}_Mm")
        cmds.setAttr(f"{mm}.matrixIn[0]", offset_matrix, type="matrix")
        cmds.connectAttr(f"{ctrl}.worldMatrix[0]", f"{mm}.matrixIn[1]")
        cmds.connectAttr(f"{mm}.matrixSum", f"{driver_jnt}.offsetParentMatrix")
    for item in constraints:
        loc = item["target"]
        left_ctrl, right_ctrl = item["left_ctrl"], item["right_ctrl"]
        con = cmds.parentConstraint(left_ctrl, right_ctrl, loc, mo=True)[0]
        weights = cmds.parentConstraint(con, q=True, wal=True)
        cmds.setAttr(f"{con}.{weights[0]}", item["left_weight"])
        cmds.setAttr(f"{con}.{weights[1]}", item["right_weight"])
        utils.dag.parent(con, con_grp)
    return driver_jnts


def setup_spline_ik_ribbon_driver_joint(curve, ik_ctrls, jnts):
    curve_fn = om.MFnNurbsCurve(om.MSelectionList().add(curve).getDagPath(0))
    total_length = curve_fn.length()
    ribbon = cmds.nurbsPlane(
        n=f"{jnts[0].split('|')[-1]}_RibbonSurf", ax=(0, 1, 0),
        w=total_length, lr=0.5, d=3, u=len(jnts) * 2, v=1, ch=False)[0]
    ribbon_shape = cmds.listRelatives(ribbon, s=True, ni=True, f=True)[0]
    for jnt in jnts:
        pos = om.MPoint(cmds.xform(jnt, q=True, ws=True, t=True))
        param = curve_fn.closestPoint(pos, space=om.MSpace.kWorld)[1]
        ratio = curve_fn.findLengthFromParam(param) / total_length
        fol_shape = cmds.createNode("follicle", n=f"{jnt.split('|')[-1]}_FolShape")
        fol = cmds.listRelatives(fol_shape, p=True, f=True)[0]
        cmds.connectAttr(f"{ribbon_shape}.local", f"{fol_shape}.inputSurface")
        cmds.connectAttr(f"{ribbon}.worldMatrix[0]", f"{fol_shape}.inputWorldMatrix")
        cmds.connectAttr(f"{fol_shape}.outTranslate", f"{fol}.translate")
        cmds.connectAttr(f"{fol_shape}.outRotate", f"{fol}.rotate")
        cmds.setAttr(f"{fol_shape}.parameterU", ratio)
        cmds.setAttr(f"{fol_shape}.parameterV", 0.5)
        driver_jnt = cmds.createNode("joint", n=f"{jnt.split('|')[-1]}_DriverJnt")
        matrix = cmds.getAttr(f"{fol}.worldMatrix[0]")
        cmds.setAttr(f"{driver_jnt}.offsetParentMatrix", matrix, type="matrix")
        driver_jnt = utils.dag.parent(driver_jnt, fol)
    for i, ctrl in enumerate(ik_ctrls):
        ratio = i / (len(ik_ctrls) - 1)
        x = (ratio - 0.5) * total_length
        ctrl_jnt = cmds.createNode("joint", n=f"{ctrl.split('|')[-1]}_CtrlJnt")
        cmds.setAttr(f"{ctrl_jnt}.translateX", x)
        cmds.setAttr(f"{ctrl_jnt}.rotateX", -180)


def setup_spline_ik_joint(driver_jnts, deform_jnts):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    for driver_jnt, deform_jnt in zip(driver_jnts, deform_jnts):
        con = cmds.parentConstraint(driver_jnt, deform_jnt)[0]
        utils.dag.parent(con, con_grp)


def setup_deform_joint(fk_jnts, ik_jnts, deform_jnts, ikfk_ctrl=None):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    if not ikfk_ctrl:
        driver_jnts = fk_jnts or ik_jnts
        for driver_jnt, deform_jnt in zip(driver_jnts, deform_jnts):
            con = cmds.parentConstraint(driver_jnt, deform_jnt)[0]
            cmds.parent(con, con_grp)
        return
    name = ikfk_ctrl.split("|")[-1].removesuffix("_IkfkCtrl")
    md = cmds.ls(f"{name}_IkfkMd", type="multiplyDivide")[0]
    rev = cmds.ls(f"{name}_IkfkRev", type="reverse")[0]
    for fk_jnt, ik_jnt, deform_jnt in zip(fk_jnts, ik_jnts, deform_jnts):
        con = cmds.parentConstraint(fk_jnt, ik_jnt, deform_jnt)[0]
        weights = cmds.parentConstraint(con, q=True, wal=True)
        cmds.connectAttr(f"{md}.outputX", f"{con}.{weights[0]}")
        cmds.connectAttr(f"{rev}.outputX", f"{con}.{weights[1]}")
        cmds.parent(con, con_grp)


def setup_hand_ctrl(hand_ctrl, jnt):
    jnt = cmds.listRelatives(jnt, parent=True, fullPath=True)[0]
    hand_wm = om.MMatrix(cmds.getAttr(f"{hand_ctrl}.worldMatrix[0]"))
    jnt_wim = om.MMatrix(cmds.getAttr(f"{jnt}.worldInverseMatrix[0]"))
    hand_lm = hand_wm * jnt_wim
    hand_name = hand_ctrl.split("|")[-1]
    hand_mm = cmds.createNode("multMatrix", n=f"{hand_name}_FollowMm")
    cmds.setAttr(f"{hand_mm}.matrixIn[0]", hand_lm, type="matrix")
    cmds.connectAttr(f"{jnt}.worldMatrix[0]", f"{hand_mm}.matrixIn[1]")
    cmds.connectAttr(f"{hand_mm}.matrixSum", f"{hand_ctrl}.offsetParentMatrix")


def setup_finger_spread_curl_ctrl(jnt, hand_ctrl, finger_ctrls, ratios):
    jnt = cmds.listRelatives(jnt, parent=True, fullPath=True)[0]
    curl_ratio, arc_ratio, spread_ratio = ratios
    name = finger_ctrls[0].split("|")[-1]
    md = cmds.createNode("multiplyDivide", n=f"{name}_SpreadCurlMd")
    cmds.setAttr(f"{md}.input2X", curl_ratio)
    cmds.setAttr(f"{md}.input2Y", arc_ratio)
    cmds.setAttr(f"{md}.input2Z", spread_ratio)
    sub = cmds.createNode("plusMinusAverage", n=f"{name}_SpreadSub")
    cmds.setAttr(f"{sub}.operation", 2)
    cmds.setAttr(f"{sub}.input1D[1]", 1)
    cmds.connectAttr(f"{hand_ctrl}.rotateZ", f"{md}.input1X")
    cmds.connectAttr(f"{hand_ctrl}.rotateX", f"{md}.input1Y")
    cmds.connectAttr(f"{hand_ctrl}.scaleZ", f"{sub}.input1D[0]")
    cmds.connectAttr(f"{sub}.output1D", f"{md}.input1Z")
    curl_cm = cmds.createNode("composeMatrix", n=f"{name}_CurlCm")
    arc_cm = cmds.createNode("composeMatrix", n=f"{name}_ArcCm")
    spread_cm = cmds.createNode("composeMatrix", n=f"{name}_SpreadCm")
    cmds.connectAttr(f"{md}.outputX", f"{curl_cm}.inputRotateZ")
    cmds.connectAttr(f"{md}.outputY", f"{arc_cm}.inputRotateZ")
    cmds.connectAttr(f"{md}.outputZ", f"{spread_cm}.inputRotateY")
    ctrl0 = finger_ctrls[0]
    ctrl0_wm = om.MMatrix(cmds.getAttr(f"{ctrl0}.worldMatrix[0]"))
    jnt_wim = om.MMatrix(cmds.getAttr(f"{jnt}.worldInverseMatrix[0]"))
    ctrl0_lm = ctrl0_wm * jnt_wim
    mm = cmds.createNode("multMatrix", n=f"{name}_Mm")
    cmds.connectAttr(f"{curl_cm}.outputMatrix", f"{mm}.matrixIn[0]")
    cmds.connectAttr(f"{arc_cm}.outputMatrix", f"{mm}.matrixIn[1]")
    cmds.connectAttr(f"{spread_cm}.outputMatrix", f"{mm}.matrixIn[2]")
    cmds.setAttr(f"{mm}.matrixIn[3]", ctrl0_lm, type="matrix")
    cmds.connectAttr(f"{jnt}.worldMatrix[0]", f"{mm}.matrixIn[4]")
    cmds.connectAttr(f"{mm}.matrixSum", f"{ctrl0}.offsetParentMatrix")
    for finger_ctrl in finger_ctrls[1:]:
        name = finger_ctrl.split("|")[-1]
        matrix = cmds.getAttr(f"{finger_ctrl}.offsetParentMatrix")
        mm = cmds.createNode("multMatrix", n=f"{name}_SpreadCurlMm")
        cmds.connectAttr(f"{curl_cm}.outputMatrix", f"{mm}.matrixIn[0]")
        cmds.connectAttr(f"{arc_cm}.outputMatrix", f"{mm}.matrixIn[1]")
        cmds.setAttr(f"{mm}.matrixIn[2]", matrix, type="matrix")
        cmds.connectAttr(f"{mm}.matrixSum", f"{finger_ctrl}.offsetParentMatrix")


def setup_foot_bank_roll_ctrl(ik_jnts, ik_ctrl, ik_handle):
    foot_jnt, ball_jnt = ik_jnts[0], ik_jnts[1]
    foot_n = foot_jnt.split("|")[-1].lower().replace("_", "")
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    grp = utils.dag.group("Group", "DrivingSystem", "FootBankRoll")
    cmds.addAttr(ik_ctrl, ln="Roll", at="double", dv=0, k=True)
    cmds.addAttr(ik_ctrl, ln="Bank", at="double", dv=0, k=True)
    foot_wm = om.MMatrix(cmds.getAttr(f"{foot_jnt}.worldMatrix[0]"))
    ball_wm = om.MMatrix(cmds.getAttr(f"{ball_jnt}.worldMatrix[0]"))
    bank_wm = om.MMatrix(foot_wm)
    toe_wm = om.MMatrix(ball_wm)
    bank_wm[13] = ball_wm[13]
    foot_wim = foot_wm.inverse()
    shapes = cmds.listRelatives(ik_ctrl, s=True, ni=True, f=True) or []
    points = []
    for shape in shapes:
        dag = om.MSelectionList().add(shape).getDagPath(0)
        curve_fn = om.MFnNurbsCurve(dag)
        for p in curve_fn.cvPositions(om.MSpace.kObject):
            world_p = p * dag.inclusiveMatrix()
            local_p = world_p * foot_wim
            if local_p.x * foot_wm[12] < 0:
                points.append(local_p)
    min_y, max_y = min(p.y for p in points), max(p.y for p in points)
    min_z, max_z = min(p.z for p in points), max(p.z for p in points)
    inner_z = max_z if foot_wm[12] > 0 else min_z
    heel_y = max_y if foot_wm[12] > 0 else min_y
    toe_y = min_y if foot_wm[12] > 0 else max_y
    inner_wm = om.MMatrix((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, inner_z, 1)) * bank_wm
    outer_wm = om.MMatrix((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, -inner_z, 1)) * bank_wm
    heel_wm = om.MMatrix((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, heel_y, 0, 1)) * bank_wm
    toe_wm = om.MMatrix((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, toe_y, 0, 1)) * bank_wm
    pivot_names = ("BankInner", "BankOuter", "Heel", "Toe", "Ball", "Foot")
    pivot_matrices = (inner_wm, outer_wm, heel_wm, toe_wm, ball_wm, foot_wm)
    pivots = []
    cmds.select(grp, r=True)
    for name, matrix in zip(pivot_names, pivot_matrices):
        pivot = cmds.joint(n=f"{foot_n}_{name}PivotJnt")
        cmds.xform(pivot, ws=True, m=matrix)
        utils.transform.to_opm(pivot)
        pivots.append(pivot)
    (bank_inner_pivot, bank_outer_pivot, heel_pivot,
     toe_pivot, ball_pivot, foot_pivot) = pivots
    ball_ikh = cmds.ikHandle(
        sj=foot_jnt, ee=ball_jnt, sol="ikSCsolver", n=f"{foot_n}_RollIkh")[0]
    ball_ikh = utils.dag.parent(ball_ikh, grp)
    cmds.setAttr(f"{ball_ikh}.translate", 0, 0, 0, type="double3")
    cmds.setAttr(f"{ball_ikh}.rotate", 0, 0, 0, type="double3")
    ik_ctrl_wm = om.MMatrix(cmds.getAttr(f"{ik_ctrl}.worldMatrix[0]"))
    inner_pivot_lm = inner_wm * ik_ctrl_wm.inverse()
    mm = cmds.createNode("multMatrix", n=f"{foot_n}_BankInnerPivotMm")
    cmds.setAttr(f"{mm}.matrixIn[0]", inner_pivot_lm, type="matrix")
    cmds.connectAttr(f"{ik_ctrl}.worldMatrix[0]", f"{mm}.matrixIn[1]")
    cmds.connectAttr(f"{mm}.matrixSum", f"{bank_inner_pivot}.offsetParentMatrix")
    cmds.connectAttr(f"{foot_pivot}.worldMatrix[0]", f"{ik_handle}.offsetParentMatrix", f=True)
    cmds.connectAttr(f"{ball_pivot}.worldMatrix[0]", f"{ball_ikh}.offsetParentMatrix")
    # con = cmds.listConnections(foot_jnt, d=False, type="orientConstraint")[0]
    # cmds.delete(con)
    # con = cmds.orientConstraint(foot_pivot, foot_jnt)[0]
    # utils.dag.parent(con, con_grp)
    loc = cmds.spaceLocator(n=f"{foot_n}_BallAimUpLoc")[0]
    loc = utils.dag.parent(loc, grp)
    cmds.connectAttr(f"{ball_pivot}.worldMatrix[0]", f"{loc}.offsetParentMatrix")
    side = 1 if "_l_" in foot_jnt else -1
    aim_con = cmds.aimConstraint(
        toe_pivot, ball_jnt, aim=(side, 0, 0), u=(0, 1, 0),
        wut="objectrotation", wuo=loc, wu=(0, 1, 0))[0]
    utils.dag.parent(aim_con, con_grp)
    bank_cond = cmds.createNode("condition", n=f"{foot_n}_BankCond")
    cmds.setAttr(f"{bank_cond}.operation", 4)  # Less Than
    cmds.connectAttr(f"{ik_ctrl}.Bank", f"{bank_cond}.firstTerm")
    cmds.setAttr(f"{bank_cond}.secondTerm", 0)
    cmds.connectAttr(f"{ik_ctrl}.Bank", f"{bank_cond}.colorIfTrueR")
    cmds.setAttr(f"{bank_cond}.colorIfFalseR", 0)
    cmds.connectAttr(f"{bank_cond}.outColorR", f"{bank_inner_pivot}.rotateY")
    cmds.setAttr(f"{bank_cond}.colorIfTrueG", 0)
    cmds.connectAttr(f"{ik_ctrl}.Bank", f"{bank_cond}.colorIfFalseG")
    cmds.connectAttr(f"{bank_cond}.outColorG", f"{bank_outer_pivot}.rotateY")
    roll_md = cmds.createNode("multiplyDivide", n=f"{foot_n}_RollMd")
    cmds.setAttr(f"{roll_md}.input2X", -1.0)
    cmds.setAttr(f"{roll_md}.input2Y", -1.0)
    cmds.setAttr(f"{roll_md}.input2Z", -1.0)
    heel_cond = cmds.createNode("condition", n=f"{foot_n}_HeelCond")
    cmds.setAttr(f"{heel_cond}.operation", 4)  # Less Than
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{heel_cond}.firstTerm")
    cmds.setAttr(f"{heel_cond}.secondTerm", 0)
    cmds.setAttr(f"{heel_cond}.colorIfFalseR", 0)
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{heel_cond}.colorIfTrueR")
    cmds.connectAttr(f"{heel_cond}.outColorR", f"{roll_md}.input1X")
    cmds.connectAttr(f"{roll_md}.outputX", f"{heel_pivot}.rotateZ")
    toe_cond = cmds.createNode("condition", n=f"{foot_n}_ToeCond")
    cmds.setAttr(f"{toe_cond}.operation", 3)  # Greater or Equal
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{toe_cond}.firstTerm")
    cmds.setAttr(f"{toe_cond}.secondTerm", 30)
    cmds.setAttr(f"{toe_cond}.colorIfFalseR", 0)
    toe_pma = cmds.createNode("plusMinusAverage", n=f"{foot_n}_ToePma")
    cmds.setAttr(f"{toe_pma}.operation", 2)  # Subtract
    cmds.setAttr(f"{toe_pma}.input1D[1]", 30)
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{toe_pma}.input1D[0]")
    cmds.connectAttr(f"{toe_pma}.output1D", f"{toe_cond}.colorIfTrueR")
    cmds.connectAttr(f"{toe_cond}.outColorR", f"{roll_md}.input1Y")
    cmds.connectAttr(f"{roll_md}.outputY", f"{toe_pivot}.rotateZ")
    ball_cond = cmds.createNode("condition", n=f"{foot_n}_BallCond")
    cmds.setAttr(f"{ball_cond}.operation", 3)  # Greater or Equal
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{ball_cond}.firstTerm")
    cmds.setAttr(f"{ball_cond}.secondTerm", 30)
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{ball_cond}.colorIfFalseR")
    ball_pma = cmds.createNode("plusMinusAverage", n=f"{foot_n}_BallPma")
    cmds.setAttr(f"{ball_pma}.operation", 2)  # Subtract
    cmds.setAttr(f"{ball_pma}.input1D[0]", 90)
    cmds.connectAttr(f"{ik_ctrl}.Roll", f"{ball_pma}.input1D[1]")
    cmds.connectAttr(f"{ball_pma}.output1D", f"{ball_cond}.colorIfTrueR")
    ball_clamp = cmds.createNode("clamp", n=f"{foot_n}_BallClamp")
    cmds.setAttr(f"{ball_clamp}.minR", 0)
    cmds.setAttr(f"{ball_clamp}.maxR", 30)
    cmds.connectAttr(f"{ball_cond}.outColorR", f"{ball_clamp}.inputR")
    cmds.connectAttr(f"{ball_clamp}.outputR", f"{roll_md}.input1Z")
    cmds.connectAttr(f"{roll_md}.outputZ", f"{ball_pivot}.rotateZ")


def setup_upper_twist_joint(deform_jnts, fkik_jnts, ikfk_ctrl, parent_jnt):
    offset_grp = utils.dag.group("Group", "DrivingSystem", "OffsetGrp")
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    grp = utils.dag.group("DrivingSystem", "TwistSystem")
    start_jnt, end_jnt = deform_jnts[0], deform_jnts[-1]
    fk_jnt, ik_jnt = fkik_jnts
    name = start_jnt.rsplit("|", 1)[-1].lower().replace("_", "")
    twist_jnt = cmds.createNode("joint", n=f"{name}_TwistJnt")
    driver_jnt = cmds.createNode("joint", n=f"{name}_DriverJnt")
    driver_01_jnt = cmds.createNode("joint", n=f"{name}_Driver01Jnt")
    up_loc = cmds.spaceLocator(n=f"{name}_TwistLoc")[0]
    cmds.matchTransform(twist_jnt, start_jnt)
    cmds.matchTransform(driver_jnt, start_jnt)
    cmds.matchTransform(driver_01_jnt, end_jnt)
    cmds.matchTransform(up_loc, start_jnt)
    twist_jnt = utils.dag.parent(twist_jnt, grp)
    driver_jnt = utils.dag.parent(driver_jnt, grp)
    driver_01_jnt = utils.dag.parent(driver_01_jnt, driver_jnt)
    up_loc = utils.dag.parent(up_loc, driver_jnt)
    start_pos = om.MVector(cmds.getAttr(f"{start_jnt}.worldMatrix[0]")[12:15])
    end_pos = om.MVector(cmds.getAttr(f"{end_jnt}.worldMatrix[0]")[12:15])
    offset = (start_pos - end_pos).length() * 0.25
    cmds.move(0, 0, offset, driver_jnt, r=True, os=True)
    utils.transform.to_opm(twist_jnt)
    utils.transform.to_opm(driver_jnt)
    utils.transform.to_opm(up_loc)
    ikh = cmds.ikHandle(sj=driver_jnt, ee=driver_01_jnt, sol="ikRPsolver", n=f"{name}_FollowIkh")[0]
    end_wm = cmds.getAttr(f"{end_jnt}.worldMatrix[0]")
    cmds.setAttr(f"{ikh}.offsetParentMatrix", end_wm, type="matrix")
    ikh = utils.dag.parent(ikh, grp)
    for axis in "XYZ":
        cmds.setAttr(f"{ikh}.translate{axis}", 0)
    side = 1 if start_pos.x > 0 else -1
    if "thigh" in start_jnt:
        side *= -1
    aim_con = cmds.aimConstraint(fk_jnt, ik_jnt, twist_jnt, aim=(side, 0, 0), u=(0, 0, 1), wut="object", wuo=up_loc)[0]
    weights = cmds.aimConstraint(aim_con, q=True, wal=True)
    ikfk_name = ikfk_ctrl.rsplit("|", 1)[-1].removesuffix("_IkfkCtrl")
    md = cmds.ls(f"{ikfk_name}_IkfkMd", type="multiplyDivide")[0]
    rev = cmds.ls(f"{ikfk_name}_IkfkRev", type="reverse")[0]
    cmds.connectAttr(f"{md}.outputX", f"{aim_con}.{weights[0]}")
    cmds.connectAttr(f"{rev}.outputX", f"{aim_con}.{weights[1]}")
    con = cmds.pointConstraint(start_jnt, twist_jnt)[0]
    utils.dag.parent(con, con_grp)
    utils.dag.parent(aim_con, con_grp)
    parent_wim = om.MMatrix(cmds.getAttr(f"{parent_jnt}.worldInverseMatrix[0]"))
    follow_wm = om.MMatrix(cmds.getAttr(f"{driver_jnt}.worldMatrix[0]"))
    follow_lm = follow_wm * parent_wim
    follow_mm = cmds.createNode("multMatrix", n=f"{name}_Follow01FollowMm")
    cmds.setAttr(f"{follow_mm}.matrixIn[0]", follow_lm, type="matrix")
    cmds.connectAttr(f"{parent_jnt}.worldMatrix[0]", f"{follow_mm}.matrixIn[1]")
    cmds.connectAttr(f"{follow_mm}.matrixSum", f"{driver_jnt}.offsetParentMatrix")
    ikh_name = ikh.rsplit("|", 1)[-1].lower().replace("_", "")
    ikh_offset = cmds.group(em=True, n=f"{ikh_name}_To_OffsetGrp", p=offset_grp)
    cmds.matchTransform(ikh_offset, ikh)
    ikh_con = cmds.parentConstraint(fk_jnt, ik_jnt, ikh_offset)[0]
    ikh_weights = cmds.parentConstraint(ikh_con, q=True, wal=True)
    cmds.connectAttr(f"{md}.outputX", f"{ikh_con}.{ikh_weights[0]}")
    cmds.connectAttr(f"{rev}.outputX", f"{ikh_con}.{ikh_weights[1]}")
    cmds.connectAttr(f"{ikh_offset}.worldMatrix[0]", f"{ikh}.offsetParentMatrix")
    utils.dag.parent(ikh_con, con_grp)
    return twist_jnt, driver_jnt


def setup_lower_twist_joint(deform_jnts, fkik_jnts, ikfk_ctrl):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    grp = utils.dag.group("DrivingSystem", "TwistSystem")
    start_jnt, end_jnt = deform_jnts[0], deform_jnts[-1]
    fk_jnt, fk_parent_jnt, ik_jnt, ik_parent_jnt = fkik_jnts
    name = start_jnt.rsplit("|", 1)[-1].lower().replace("_", "")
    driver_jnt = cmds.createNode("joint", n=f"{name}_DriverJnt")
    up_loc = cmds.spaceLocator(n=f"{name}_TwistLoc")[0]
    cmds.matchTransform(driver_jnt, start_jnt)
    cmds.matchTransform(up_loc, start_jnt)
    driver_jnt = utils.dag.parent(driver_jnt, grp)
    up_loc = utils.dag.parent(up_loc, grp)
    start_pos = om.MVector(cmds.getAttr(f"{start_jnt}.worldMatrix[0]")[12:15])
    end_pos = om.MVector(cmds.getAttr(f"{end_jnt}.worldMatrix[0]")[12:15])
    offset = (start_pos - end_pos).length() * 0.1
    cmds.move(0, offset, 0, up_loc, r=True, os=True)
    utils.transform.to_opm(driver_jnt)
    utils.transform.to_opm(up_loc)
    ikfk_name = ikfk_ctrl.rsplit("|", 1)[-1].removesuffix("_IkfkCtrl")
    md = cmds.ls(f"{ikfk_name}_IkfkMd", type="multiplyDivide")[0]
    rev = cmds.ls(f"{ikfk_name}_IkfkRev", type="reverse")[0]
    side = 1 if start_pos.x > 0 else -1
    if "lowerarm" in end_jnt:
        side *= -1
    aim_con = cmds.aimConstraint(fk_jnt, ik_jnt, driver_jnt, aim=(side, 0, 0), u=(0, 1, 0), wut="object", wuo=up_loc)[0]
    aim_weights = cmds.aimConstraint(aim_con, q=True, wal=True)
    cmds.connectAttr(f"{md}.outputX", f"{aim_con}.{aim_weights[0]}")
    cmds.connectAttr(f"{rev}.outputX", f"{aim_con}.{aim_weights[1]}")
    point_con = cmds.pointConstraint(start_jnt, driver_jnt)[0]
    up_con = cmds.parentConstraint(fk_parent_jnt, ik_parent_jnt, up_loc, mo=True)[0]
    up_weights = cmds.parentConstraint(up_con, q=True, wal=True)
    cmds.connectAttr(f"{md}.outputX", f"{up_con}.{up_weights[0]}")
    cmds.connectAttr(f"{rev}.outputX", f"{up_con}.{up_weights[1]}")
    utils.dag.parent(aim_con, con_grp)
    utils.dag.parent(point_con, con_grp)
    utils.dag.parent(up_con, con_grp)
    return driver_jnt


def setup_twist_deform_joint(deform_jnts, driver_jnt, twist_jnt=None):
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    name = deform_jnts[0].rsplit("|", 1)[-1].lower().replace("_", "")
    if twist_jnt:
        parent_con = cmds.listConnections(deform_jnts[0], d=False, type="parentConstraint")[0]
        for axis in "XYZ":
            cmds.disconnectAttr(f"{parent_con}.constraintRotate{axis}", f"{deform_jnts[0]}.rotate{axis}")
        con = cmds.orientConstraint(twist_jnt, deform_jnts[0])[0]
        utils.dag.parent(con, con_grp)
        output_jnts = (deform_jnts[2], deform_jnts[1])
    else:
        output_jnts = (deform_jnts[1], deform_jnts[2])
    for index, (joint, ratio) in enumerate(zip(output_jnts, (2.0 / 3.0, 1.0 / 3.0)), 1):
        twist_md = cmds.createNode("multiplyDivide", n=f"{name}_Twist0{index}Md")
        cmds.setAttr(f"{twist_md}.input2X", ratio)
        cmds.connectAttr(f"{driver_jnt}.rotateX", f"{twist_md}.input1X")
        cmds.connectAttr(f"{twist_md}.outputX", f"{joint}.rotateX")


def connect_chain_driver(source, targets):
    offset_grp = utils.dag.group("Group", "DrivingSystem", "OffsetGrp")
    con_grp = utils.dag.group("Group", "DrivingSystem", "Constraints")
    source = cmds.listRelatives(source, p=True, f=True, type="joint")[0]
    source_name = source.split("|")[-1].lower().replace("_", "")
    source_iwm = om.MMatrix(cmds.getAttr(f"{source}.worldInverseMatrix[0]"))
    for target in targets:
        target_name = target.split("|")[-1].lower().replace("_", "")
        target_wm = om.MMatrix(cmds.getAttr(f"{target}.worldMatrix[0]"))
        target_lm = target_wm * source_iwm
        # source_offset = cmds.group(em=True, n=f"{source_name}_To_{target_name}_OffsetGrp", p=offset_grp)
        target_offset = cmds.group(em=True, n=f"{target_name}_To_OffsetGrp", p=offset_grp)
        cmds.setAttr(f"{target_offset}.offsetParentMatrix", target_wm, type="matrix")
        source_mm = cmds.createNode("multMatrix", n=f"{source_name}_To_{target_name}_OffsetMm")
        cmds.setAttr(f"{source_mm}.matrixIn[0]", target_lm, type="matrix")
        cmds.connectAttr(f"{source}.worldMatrix[0]", f"{source_mm}.matrixIn[1]")
        # cmds.connectAttr(f"{source_mm}.matrixSum", f"{source_offset}.offsetParentMatrix")
        cmds.connectAttr(f"{target_offset}.worldMatrix[0]", f"{target}.offsetParentMatrix")
        con = cmds.parentConstraint(source, target_offset, mo=True)[0]
        utils.dag.parent(con, con_grp)
