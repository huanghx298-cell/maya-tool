

import maya.cmds as cmds
import rig.build.ctrl as ctrl
import rig.build.driver as driver
import rig.utils.utils as utils


def ue5_skeleton_ctrl(schema, jnts):
    deform_jnts = classify_joints(schema, jnts)
    fk_ctrls, ik_ctrls, ikfk_ctrls, hand_ctrls, curves = {}, {}, {}, {}, {}
    fk_ctrls["root"] = ctrl.create_root()
    for key in ("arm_l", "arm_r"):
        fk_ctrls[key] = ctrl.create_fk(deform_jnts[key][1:], "limb")
        ik_ctrls[key] = ctrl.create_ik(deform_jnts[key][1:])
        ikfk_ctrls[key] = ctrl.create_ikfk(deform_jnts[key][1:3])
        ctrl.setup_ikfk_visibility(fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key][0])
        clavicle_ctrl = ctrl.create_clavicle(deform_jnts[key][:2])
        fk_ctrls[key] = clavicle_ctrl + fk_ctrls[key]
        fk_ctrls[key] = ctrl.setup_fk_chain(fk_ctrls[key])
        ctrl.setup_space_follow(fk_ctrls["root"][0], ik_ctrls[key])
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key])
    for key in ("leg_l", "leg_r"):
        fk_ctrls[key] = ctrl.create_fk(deform_jnts[key], "limb")
        ik_ctrls[key] = ctrl.create_ik(deform_jnts[key][:-1])
        ikfk_ctrls[key] = ctrl.create_ikfk(deform_jnts[key][:2])
        ctrl.setup_ikfk_visibility(fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key][0])
        fk_ctrls[key] = ctrl.setup_fk_chain(fk_ctrls[key])
        ctrl.setup_ik_shape(ik_ctrls[key][-1], deform_jnts[key][2:], True)
        ctrl.setup_space_follow(fk_ctrls["root"][0], ik_ctrls[key])
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key])
    for key in ("spine",):
        fk_ctrls[key] = ctrl.create_fk(deform_jnts[key][:-1], "spine")
        curves[key], ik_ctrls[key] = ctrl.create_ik_spline(deform_jnts[key][:-1])
        ikfk_ctrls[key] = ctrl.create_ikfk(deform_jnts[key][2:4])
        ctrl.setup_ikfk_visibility(fk_ctrls[key], ik_ctrls[key], ikfk_ctrls[key][0])
        fk_ctrls[key] = ctrl.setup_fk_chain(fk_ctrls[key])
        clavicle_ctrls = [fk_ctrls["arm_l"][0], fk_ctrls["arm_r"][0]]
        ctrl.connect_chain_driver(deform_jnts[key][-1], clavicle_ctrls)
        ctrl.setup_space_follow(fk_ctrls["root"][0], [ik_ctrls[key][0]])
        ctrl.setup_space_follow(fk_ctrls["root"][0], [ik_ctrls[key][2]])
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key])
    for key in ("hand_l", "hand_r"):
        hand_ctrls[key] = ctrl.create_hand(deform_jnts[f"arm_{key[-1]}"][2:])
        fk_ctrls[key] = []
        for finger_jnts in deform_jnts[key]:
            finger_ctrls = ctrl.create_fk(finger_jnts, "finger", f"{key}_FkCtrlGrp")
            finger_ctrls = ctrl.setup_fk_chain(finger_ctrls)
            ctrl.lock_transform(finger_ctrls)
            fk_ctrls[key].append(finger_ctrls)
    return {"fk": fk_ctrls, "ik": ik_ctrls, "ikfk": ikfk_ctrls,
            "hand": hand_ctrls, "curve": curves}


def ue5_skeleton_driver(schema, jnts, ctrls):
    deform_jnts = classify_joints(schema, jnts)
    fk_ctrls, ik_ctrls, ikfk_ctrls = ctrls["fk"], ctrls["ik"], ctrls["ikfk"]
    hand_ctrls, curves = ctrls["hand"], ctrls["curve"]
    fk_jnts, ik_jnts = {}, {}
    for key in ("arm_l", "arm_r"):
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key], False)
        fk_jnts[key] = driver.duplicate_skeleton(deform_jnts[key], "Fk")
        ik_jnts[key] = driver.duplicate_skeleton(deform_jnts[key], "Ik")
        driver.setup_fk_joint(fk_ctrls[key], fk_jnts[key])
        driver.setup_fk_joint([fk_ctrls[key][0]], [ik_jnts[key][0]])
        driver.setup_ik_joint(ik_ctrls[key], ik_jnts[key][1:])
        driver.setup_deform_joint(fk_jnts[key], ik_jnts[key], deform_jnts[key], ikfk_ctrls[key][0])
    for key in ("leg_l", "leg_r"):
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key], False)
        fk_jnts[key] = driver.duplicate_skeleton(deform_jnts[key], "Fk")
        ik_jnts[key] = driver.duplicate_skeleton(deform_jnts[key], "Ik")
        driver.setup_fk_joint(fk_ctrls[key], fk_jnts[key])
        ik_handle = driver.setup_ik_joint(ik_ctrls[key], ik_jnts[key][:-1])
        driver.setup_deform_joint(fk_jnts[key], ik_jnts[key], deform_jnts[key], ikfk_ctrls[key][0])
        driver.setup_foot_bank_roll_ctrl(ik_jnts[key][2:], ik_ctrls[key][1], ik_handle)
    for key in ("spine",):
        ctrl.lock_transform(fk_ctrls[key] + ik_ctrls[key] + ikfk_ctrls[key], False)
        fk_jnts[key] = driver.duplicate_skeleton(deform_jnts[key][:5], "Fk")
        ik_jnts[key] = driver.duplicate_skeleton(deform_jnts[key][:5], "Ik")
        driver.setup_fk_joint(fk_ctrls[key], fk_jnts[key])
        driver_jnts = driver.setup_spline_ik_curve_driver_joint(curves[key][0], ik_ctrls[key], ik_jnts[key])
        driver.setup_spline_ik_joint(driver_jnts, ik_jnts[key])
        driver.setup_deform_joint(fk_jnts[key], ik_jnts[key], deform_jnts[key], ikfk_ctrls[key][0])
    for key in ("hand_l", "hand_r"):
        driver.setup_hand_ctrl(hand_ctrls[key][0], deform_jnts[f"arm_{key[-1]}"][-1])
        for finger_ctrls, finger_jnts in zip(fk_ctrls[key], deform_jnts[key]):
            ctrl.lock_transform(finger_ctrls, False)
            driver.setup_fk_joint(finger_ctrls, finger_jnts)
        curl_ratios = (0.7, 1.0, 1.1, 1.15, 1.2)
        arc_ratios = (-0.25, -0.75, -0.25, 0.35, 0.65)
        spread_ratios = (-27, -9, 0, 9, 18)
        finger_ratios = zip(curl_ratios, arc_ratios, spread_ratios)
        for finger_ctrls, ratios in zip(fk_ctrls[key], finger_ratios):
            driver.setup_finger_spread_curl_ctrl(
                deform_jnts[f"arm_{key[-1]}"][-1], hand_ctrls[key][0], finger_ctrls, ratios)
    for key in ("twist_l", "twist_r"):
        side = key[-1]
        upper, lower, thigh, foot = deform_jnts[key]
        arm_fk, arm_ik = fk_jnts[f"arm_{side}"], ik_jnts[f"arm_{side}"]
        leg_fk, leg_ik = fk_jnts[f"leg_{side}"], ik_jnts[f"leg_{side}"]
        arm_ikfk, leg_ikfk = ikfk_ctrls[f"arm_{side}"][0], ikfk_ctrls[f"leg_{side}"][0]
        upper_twist, upper_driver = driver.setup_upper_twist_joint(
            upper, (arm_fk[2], arm_ik[2]), arm_ikfk, fk_ctrls[f"arm_{side}"][0])
        thigh_twist, thigh_driver = driver.setup_upper_twist_joint(
            thigh, (leg_fk[1], leg_ik[1]), leg_ikfk, ik_jnts["spine"][0])
        lower_driver = driver.setup_lower_twist_joint(
            lower, arm_fk[2:4] + arm_ik[2:4], arm_ikfk)
        foot_driver = driver.setup_lower_twist_joint(
            foot, leg_fk[1:3] + leg_ik[1:3], leg_ikfk)
        drivers = [
            (upper, upper_driver, upper_twist),
            (thigh, thigh_driver, thigh_twist),
            (lower, lower_driver),
            (foot, foot_driver),
        ]
        for args in drivers:
            driver.setup_twist_deform_joint(*args)


def classify_joints(schema, jnts):
    joint_map = {jnt.rsplit("|", 1)[-1]: jnt for jnt in jnts}
    arm_l = [joint_map[f"{name}_l"] for name in schema["arm"]]
    arm_r = [joint_map[f"{name}_r"] for name in schema["arm"]]
    leg_l = [joint_map[f"{name}_l"] for name in schema["leg"]]
    leg_r = [joint_map[f"{name}_r"] for name in schema["leg"]]
    spine = [joint_map[name] for name in schema["spine"]]
    hand_l = [[joint_map[f"{name}_l"] for name in names] for names in schema["hand"]]
    hand_r = [[joint_map[f"{name}_r"] for name in names] for names in schema["hand"]]
    twist_l = [[joint_map[f"{name}_l"] for name in names] for names in schema["twist"]]
    twist_r = [[joint_map[f"{name}_r"] for name in names] for names in schema["twist"]]
    deform_jnts = {
        "arm_l": arm_l, "arm_r": arm_r,
        "leg_l": leg_l, "leg_r": leg_r,
        "spine": spine,
        "hand_l": hand_l, "hand_r": hand_r,
        "twist_l": twist_l, "twist_r": twist_r,
    }
    return deform_jnts


def twist_hierarchy(schema, jnts, rollback=False):
    jnts_map = {jnt.split("|")[-1]: jnt for jnt in jnts}
    twist_jnts = []
    for side in ("l", "r"):
        for chains in schema.values():
            for chain in (chains if rollback else reversed(chains)):
                chain = tuple(f"{jnt}_{side}" for jnt in chain)
                pairs = ((chain[0], child) for child in reversed(
                    chain[1:])) if rollback else zip(chain, chain[1:])
                for parent, child in pairs:
                    jnts_map[child] = utils.dag.parent(jnts_map[child], jnts_map[parent])
                twist_jnts.extend([jnts_map[jnt] for jnt in chain])
    return twist_jnts
