

import maya.cmds as cmds
import data.main as data


def fk(part, n, p):
    idx = CTRL["color"]["cyan"]
    scale = {"root": 40.0, "spine": 20.0, "limb": 11.0, "finger": 2.0}[part]
    points = [tuple(v * scale for v in point) for point in CTRL["circle"]]
    points += points[:3]
    knots = list(range(-2, len(points)))
    ctrl = cmds.curve(d=3, p=points, knot=knots, per=True, name=n)
    shape = cmds.listRelatives(ctrl, s=True, f=True)[0]
    cmds.setAttr(shape + ".overrideEnabled", 1)
    cmds.setAttr(shape + ".overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    if "|" in ctrl:
        ctrl = ctrl.rsplit("|", 1)[-1]
    return f"{p}|{ctrl}"


def ik(part, n, p):
    idx = CTRL["color"]["red"]
    shapes = {"spline": "flat_cube", "pole": "pole_vector", "cube": "cube"}
    points = CTRL[shapes[part]]
    curves = [cmds.curve(d=1, p=curve) for curve in points]
    ctrl = cmds.rename(curves[0], n)
    for curve in curves[1:]:
        shape = cmds.listRelatives(curve, s=True, f=True)[0]
        cmds.parent(shape, ctrl, s=True, r=True)
        cmds.delete(curve)
    for shape in cmds.listRelatives(ctrl, s=True, f=True):
        cmds.setAttr(shape + ".overrideEnabled", 1)
        cmds.setAttr(shape + ".overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    return f"{p}|{ctrl}"


def ikCircle(part, n, p):
    idx = CTRL["color"]["red"]
    scale = {"spline": 20.0}[part]
    points = [tuple(v * scale for v in point) for point in CTRL["circle"]]
    points += points[:3]
    knots = list(range(-2, len(points)))
    ctrl = cmds.curve(d=3, p=points, knot=knots, per=True, name=n)
    shape = cmds.listRelatives(ctrl, s=True, f=True)[0]
    cmds.setAttr(shape + ".overrideEnabled", 1)
    cmds.setAttr(shape + ".overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    return f"{p}|{ctrl}"


def clavicle(n, p):
    idx = CTRL["color"]["yellow"]
    curves = [cmds.curve(d=degree, p=points) for degree, points in zip(
        (3, 1, 3, 1), CTRL["clavicle"])]
    ctrl = cmds.rename(curves[0], n)
    for curve in curves[1:]:
        shape = cmds.listRelatives(curve, s=True, f=True)[0]
        cmds.parent(shape, ctrl, s=True, r=True)
        cmds.delete(curve)
    for shape in cmds.listRelatives(ctrl, s=True, f=True):
        cmds.setAttr(shape + ".overrideEnabled", 1)
        cmds.setAttr(shape + ".overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    return f"{p}|{ctrl}"


def ikfk(n, p):
    idx = CTRL["color"]["blue"]
    ctrl = cmds.curve(d=1, p=CTRL["ikfk_switch"], name=n)
    shape = cmds.listRelatives(ctrl, s=True, f=True)[0]
    cmds.setAttr(shape + ".overrideEnabled", 1)
    cmds.setAttr(shape + ".overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    return f"{p}|{ctrl}"


def sphere(n, p):
    idx = CTRL["color"]["yellow"]
    scale = 2.0
    points = [tuple(v * scale for v in point) for point in CTRL["circle"]]
    points += points[:3]
    knots = list(range(-2, len(points)))
    ctrl = cmds.curve(d=3, p=points, k=knots, per=True, n=n)
    circle_01 = cmds.curve(d=3, p=points, k=knots, per=True)
    circle_02 = cmds.curve(d=3, p=points, k=knots, per=True)
    cmds.rotate(0, 0, 90, circle_01)
    cmds.rotate(0, 90, 0, circle_02)
    cmds.makeIdentity(circle_01, a=True, r=True)
    cmds.makeIdentity(circle_02, a=True, r=True)
    shape_01 = cmds.listRelatives(circle_01, s=True, f=True)[0]
    shape_02 = cmds.listRelatives(circle_02, s=True, f=True)[0]
    cmds.parent(shape_01, shape_02, ctrl, s=True, r=True)
    cmds.delete(circle_01, circle_02)
    for shape in cmds.listRelatives(ctrl, s=True, f=True):
        cmds.setAttr(f"{shape}.overrideEnabled", 1)
        cmds.setAttr(f"{shape}.overrideColor", idx)
    ctrl = cmds.parent(ctrl, p)[0]
    return f"{p}|{ctrl}"


CTRL = data.CTRL_SCHEMA.data
