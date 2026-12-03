

import data.main as data
import rig.features.scene as scene
import rig.features.autorig as autorig
import rig.features.ctrl as ctrl
import rig.features.skin_weight as skin_weight
import rig.features.joint as joint


@scene.System.undo_chunk
def rebuild_animation_skeleton():
    twist_schema = data.RIG_schema.rebuild_twist()
    joint.rebuild_twist_skeleton(twist_schema)
    joint.lock_center(False)
    joint.mirror_skeleton()


def save_skin_weight(save=True):
    mesh = scene.select()
    if save:
        data.RIG.skin_weight(skin_weight.save(mesh))
    else:
        skin_weight.load(data.RIG.skin_weight(), mesh)


def save_selection(key, save=True):
    if save:
        selected = scene.select()
        data.RIG.scene(key, selected)
        return selected
    return data.RIG.scene(key)


class AutoRig:

    @scene.System.undo_chunk
    def setup_skeleton():
        selection = data.RIG.scene("Main Mesh_00")
        selection = autorig.setup_meshes(selection)
        data.RIG.scene("Main Mesh_00", selection)
        jnts = autorig.get_ue5_skeleton()
        scale = autorig.match_skeleton(selection, jnts)
        data.RIG.scene("scale", scale)
        data.CTRL_SCHEMA.update_ctrl_schema()
        autorig.lock_center_joint(jnts)

    @scene.System.undo_chunk
    def orient_skeleton():
        jnt_groups = data.RIG.scene("joint")
        autorig.orient_skeleton(jnt_groups)

    @scene.System.undo_chunk
    def mirror_skeleton():
        jnt_groups = data.RIG.scene("joint")
        autorig.mirror_skeleton(jnt_groups)

    @scene.System.undo_chunk
    def build_all_ctrls():
        jnt_groups = data.RIG.scene("joint")
        jnts = autorig.get_ue5_skeleton()
        autorig.lock_center_joint(jnts, False)
        ctrls = autorig.build_all_ctrls(jnt_groups)
        data.RIG.scene("ctrls", ctrls)

    @scene.System.undo_chunk
    def body_auto():
        ctrls = data.RIG.scene("ctrls")
        jnt_groups = data.RIG.scene("joint")
        autorig.build_all_driver(jnt_groups, ctrls)
        print("\n" + "=" * 60)
        print("AUTO RIG LITE UE5 BUILD SUCCESS")
        print("=" * 60 + "\n")


class RigTool:

    @scene.System.undo_chunk
    def joint_orient(flip=False):
        jnts = scene.select("joint", sort=flip)
        if flip:
            joint.flip_orient(jnts)
        else:
            joint.orient_joint(jnts)

    @scene.System.undo_chunk
    def rename_joint(key):
        jnts = scene.select()
        joint.rename(jnts, key)

    @scene.System.undo_chunk
    def opm_parent():
        objects = scene.select()
        scene.bake_transform(objects)
        scene.opm_parent(objects)

    @scene.System.undo_chunk
    def add_space_switch():
        ctrls = scene.Selection.ctrl()
        ctrl.setup_space_follow(ctrls)

    @scene.System.undo_chunk
    def create_corrective_joints():
        jnt = scene.select("joint")
        joint.create_corrective_joints(jnt)

    @scene.System.undo_chunk
    def set_corrective_joints():
        jnt = scene.select("joint")
        joint.set_corrective_joints(jnt)


class CtrlTool:

    @scene.System.undo_chunk
    def mirror_ctrl():
        selected_ctrl = scene.select()
        ctrl.mirror_ctrl(selected_ctrl[0])

    @scene.System.undo_chunk
    def create_cube():
        ctrl.create_cube(ctrl_tool.CTRL)

    @scene.System.undo_chunk
    def set_color(key):
        ctrls = scene.Selection.get()
        ctrl.set_color(ctrl_tool.CTRL, ctrls, key)

    CTRL = data.CTRL_SCHEMA.data
