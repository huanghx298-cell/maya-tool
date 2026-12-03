

import maya.cmds as cmds
import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma


def delete(meshes):
    skin_clusters = set()
    for mesh in meshes:
        skin_clusters.update(cmds.ls(cmds.listHistory(mesh), type="skinCluster"))
    if skin_clusters:
        cmds.delete(list(skin_clusters))


def save(meshes):
    skin_data = {}
    for mesh in meshes:
        skin = cmds.ls(cmds.listHistory(mesh), type="skinCluster")[0]
        skin_obj = om.MSelectionList().add(skin).getDependNode(0)
        skin_fn = oma.MFnSkinCluster(skin_obj)
        influences = skin_fn.influenceObjects()
        joints = [x.fullPathName() for x in influences]
        mesh = cmds.skinCluster(skin, q=True, geometry=True)[0]
        mesh_path = om.MSelectionList().add(mesh).getDagPath(0)
        mesh_fn = om.MFnMesh(mesh_path)
        vertex_count = mesh_fn.numVertices
        positions = mesh_fn.getPoints(om.MSpace.kWorld)
        component_fn = om.MFnSingleIndexedComponent()
        component = component_fn.create(om.MFn.kMeshVertComponent)
        component_fn.addElements(range(vertex_count))
        weights, influence_count = skin_fn.getWeights(mesh_path, component)
        for vertex_id in range(vertex_count):
            pos = positions[vertex_id]
            offset = vertex_id * influence_count
            vertex_weights = {}
            for joint_id in range(influence_count):
                weight = weights[offset + joint_id]
                if weight > 0:
                    vertex_weights[joints[joint_id]] = weight
            skin_data[f"{pos.x},{pos.y},{pos.z}"] = vertex_weights
    return skin_data


def load(skin_data, meshes):
    for mesh in meshes:
        mesh_path = om.MSelectionList().add(mesh).getDagPath(0)
        mesh_fn = om.MFnMesh(mesh_path)
        positions = mesh_fn.getPoints(om.MSpace.kWorld)
        joints = set()
        for vertex_id, pos in enumerate(positions):
            key = f"{pos.x},{pos.y},{pos.z}"
            if key not in skin_data:
                raise RuntimeError(
                    f"Vertex position not found: {mesh}.vtx[{vertex_id}]")
            vertex_weights = skin_data[key]
            joints.update(vertex_weights)
        joints = list(joints)
        skin = cmds.skinCluster(joints[0], mesh, tsb=True)[0]
        cmds.skinCluster(skin, e=True, ai=joints[1:], wt=0.0)
        skin_fn = oma.MFnSkinCluster(
            om.MSelectionList().add(skin).getDependNode(0))
        vertex_count = mesh_fn.numVertices
        component_fn = om.MFnSingleIndexedComponent()
        component = component_fn.create(om.MFn.kMeshVertComponent)
        component_fn.addElements(range(vertex_count))
        influences = skin_fn.influenceObjects()
        influence_count = len(influences)
        influence_ids = {x.fullPathName(): i for i, x in enumerate(influences)}
        weights = om.MDoubleArray(vertex_count * influence_count, 0.0)
        for vertex_id, pos in enumerate(positions):
            vertex_weights = skin_data[f"{pos.x},{pos.y},{pos.z}"]
            for joint, weight in vertex_weights.items():
                joint_id = influence_ids[joint]
                index = vertex_id * influence_count + joint_id
                weights[index] = weight
        influence_ids = om.MIntArray(range(influence_count))
        skin_fn.setWeights(mesh_path, component, influence_ids, weights, False)
