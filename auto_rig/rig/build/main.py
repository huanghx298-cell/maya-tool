

import rig.build.ctrl as ctrl
import rig.build.driver as driver


def arm_ctrl(jnts):
    fk_ctrls = ctrl.create_fk(jnts[1:], "limb")
    ik_ctrls = ctrl.create_ik(jnts[1:])
    ikfk_ctrls = ctrl.create_ikfk(jnts[1:3])
    ctrl.setup_ikfk_visibility(fk_ctrls, ik_ctrls, ikfk_ctrls[0])
    clavicle_ctrl = ctrl.create_clavicle(jnts[:2])
    fk_ctrls = clavicle_ctrl + fk_ctrls
    fk_ctrls = ctrl.setup_fk_chain(fk_ctrls)
    ctrl.lock_transform(fk_ctrls + ik_ctrls + ikfk_ctrls)
    return fk_ctrls, ik_ctrls, ikfk_ctrls


def leg_ctrl(jnts):
    fk_ctrls = ctrl.create_fk(jnts, "limb")
    ik_ctrls = ctrl.create_ik(jnts)
    ikfk_ctrls = ctrl.create_ikfk(jnts[:2])
    ctrl.setup_ikfk_visibility(fk_ctrls, ik_ctrls, ikfk_ctrls[0])
    fk_ctrls = ctrl.setup_fk_chain(fk_ctrls)
    ctrl.lock_transform(fk_ctrls + ik_ctrls + ikfk_ctrls)
    return fk_ctrls, ik_ctrls, ikfk_ctrls


def spine_ctrl(jnts):
    fk_ctrls = ctrl.create_fk(jnts, "spine")
    curve, ik_ctrls = ctrl.create_ik_spline(jnts)
    ikfk_ctrls = ctrl.create_ikfk(jnts[2:4])
    ctrl.setup_ikfk_visibility(fk_ctrls, ik_ctrls, ikfk_ctrls[0])
    fk_ctrls = ctrl.setup_fk_chain(fk_ctrls)
    ctrl.lock_transform(fk_ctrls + ik_ctrls + ikfk_ctrls)
    return fk_ctrls, ik_ctrls, ikfk_ctrls, curve


def finger_ctrls(finger_chains, key, side):
    result = []
    for finger_jnts in finger_chains:
        first_name = finger_jnts[0].rsplit("|", 1)[-1]
        ctrl_jnts = finger_jnts[1:] if "metacarpal" in first_name else finger_jnts
        finger_ctrls = ctrl.create_fk(ctrl_jnts, "finger", f"{key}_{side}_FkCtrlGrp")
        finger_ctrls = ctrl.setup_fk_chain(finger_ctrls)
        ctrl.lock_transform(finger_ctrls)
        result.append(finger_ctrls)
    return result


def arm_driver(key, side, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls):
    ctrl.lock_transform(fk_ctrls[key][side] + ik_ctrls[key][side] + ikfk_ctrls[key][side], False)
    fk_jnts = driver.duplicate_skeleton(deform_jnts[key][side], "Fk")
    ik_jnts = driver.duplicate_skeleton(deform_jnts[key][side], "Ik")
    driver.setup_fk_joint(fk_ctrls[key][side], fk_jnts)
    driver.setup_fk_joint([fk_ctrls[key][side][0]], [ik_jnts[0]])
    driver.setup_ik_joint(ik_ctrls[key][side], ik_jnts[1:])
    driver.setup_deform_joint(fk_jnts, ik_jnts, deform_jnts[key][side], ikfk_ctrls[key][side][0])
    driver.connect_chain_driver(deform_jnts[key][side][0], [fk_ctrls[key][side][0]])
    return fk_jnts, ik_jnts


def leg_driver(key, side, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls):
    ctrl.lock_transform(fk_ctrls[key][side] + ik_ctrls[key][side] + ikfk_ctrls[key][side], False)
    fk_jnts = driver.duplicate_skeleton(deform_jnts[key][side], "Fk")
    ik_jnts = driver.duplicate_skeleton(deform_jnts[key][side], "Ik")
    driver.setup_fk_joint(fk_ctrls[key][side], fk_jnts)
    ik_handle = driver.setup_ik_joint(ik_ctrls[key][side], ik_jnts)
    driver.setup_deform_joint(fk_jnts, ik_jnts, deform_jnts[key][side], ikfk_ctrls[key][side][0])
    driver.connect_chain_driver(deform_jnts[key][side][0], [fk_ctrls[key][side][0], ik_jnts[0]])
    return fk_jnts, ik_jnts, ik_handle


def spine_driver(key, deform_jnts, fk_ctrls, ik_ctrls, ikfk_ctrls, curves):
    ctrl.lock_transform(fk_ctrls[key][0] + ik_ctrls[key][0] + ikfk_ctrls[key][0], False)
    fk_jnts = driver.duplicate_skeleton(deform_jnts[key][0], "Fk")
    ik_jnts = driver.duplicate_skeleton(deform_jnts[key][0], "Ik")
    driver.setup_fk_joint(fk_ctrls[key][0], fk_jnts)
    driver_jnts = driver.setup_spline_ik_curve_driver_joint(curves[key][0][0], ik_ctrls[key][0], ik_jnts)
    driver.setup_spline_ik_joint(driver_jnts, ik_jnts)
    driver.setup_deform_joint(fk_jnts, ik_jnts, deform_jnts[key][0], ikfk_ctrls[key][0][0])
    return fk_jnts, ik_jnts


def hand_driver(key, side, deform_jnts, fk_ctrls, hand_ctrls):
    driver.setup_hand_ctrl(hand_ctrls[key][side][0], deform_jnts[key][side][0][0])
    for finger_ctrls, finger_jnts in zip(fk_ctrls[key][side], deform_jnts[key][side]):
        first_name = finger_jnts[0].rsplit("|", 1)[-1]
        ctrl_jnts = finger_jnts[1:] if "metacarpal" in first_name else finger_jnts
        ctrl.lock_transform(finger_ctrls, False)
        driver.setup_fk_joint(finger_ctrls, ctrl_jnts)
    curl_ratios = (1.2, 1.15, 1.1, 1.0, 0.7)
    arc_ratios = (0.65, 0.35, -0.25, -0.75, -0.25)
    spread_ratios = (18, 9, 0, -9, -27)
    finger_ratios = zip(curl_ratios, arc_ratios, spread_ratios)
    for finger_ctrls, ratios in zip(fk_ctrls[key][side], finger_ratios):
        driver.setup_finger_spread_curl_ctrl(
            deform_jnts[key][side][0][0], hand_ctrls[key][side][0], finger_ctrls, ratios)


def foot_driver(key, side, ik_jnts, deform_jnts, ik_ctrls, ik_handles):
    leg_key = key.replace("Foot", "Leg")
    foot_jnts = driver.duplicate_skeleton(deform_jnts[key][side], "Ik")
    driver.setup_deform_joint(None, ik_jnts[leg_key][side][2:], foot_jnts[:1])
    driver.setup_deform_joint(None, foot_jnts[1:], deform_jnts[key][side][1:])
    driver.setup_foot_bank_roll_ctrl(
        foot_jnts, ik_ctrls[leg_key][side][1], ik_handles[leg_key][side])
