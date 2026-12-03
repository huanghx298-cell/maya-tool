

import json
from pathlib import Path


class rig:

    selection_path = Path(__file__).parent / "scene" / "selection.json"
    skin_weight_path = Path(__file__).parent / "scene" / "skin_weight.json"

    def __init__(self, scene=None):
        for path in (self.selection_path, self.skin_weight_path):
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text("{}", encoding="utf-8")
        self.set_scene(scene)

    def set_scene(self, scene=None):
        if scene is None:
            with open(self.selection_path, "r") as f:
                data = json.load(f)
            scenes = list(data)
            self.scene_name = scenes[0] if scenes else None
            return scenes
        self.scene_name = scene

    def scene(self, key, value=None):
        with open(self.selection_path, "r") as f:
            data = json.load(f)
        group = data.setdefault(self.scene_name, {})
        if key == "key":
            return list(group)
        if key == "joint":
            return {name: value for name, value in group.items()
                    if name not in ("scale", "ctrls")
                    and not name.startswith("Main Mesh")}
        if value is None:
            result = group.get(key, [])
            if key.startswith("Hand"):
                result = [jnt for chain in result for jnt in chain]
            return result
        if key.startswith("Hand"):
            joints = value[1:]
            value = []
            for root in joints:
                is_child = False
                for parent in joints:
                    if root.startswith(parent + "|"):
                        is_child = True
                        break
                if is_child:
                    continue
                chain = []
                for jnt in joints:
                    if jnt == root or jnt.startswith(root + "|"):
                        chain.append(jnt)
                value.append(chain)
        group[key] = value
        with open(self.selection_path, "w") as f:
            json.dump(data, f, indent=4)

    def skin_weight(self, value=None):
        with open(self.skin_weight_path, "r") as f:
            data = json.load(f)
        if value is None:
            return data.get(self.scene_name, {})
        data[self.scene_name] = value
        with open(self.skin_weight_path, "w") as f:
            json.dump(data, f, indent=4)


class rig_schema:

    def orient():
        data = UE5_SKELETON
        return {"spine": (data["spine"] + data["head"],),
                "leg": (data["leg"],), "arm": (data["arm"],),
                "hand": data["hand"]}

    def rebuild_twist():
        data = UE5_SKELETON
        return {"arm": data["arm"][1:], "leg": data["leg"][:-1]}

    def body():
        data = UE5_SKELETON
        return {
            "arm": data["arm"],
            "leg": data["leg"],
            "spine": data["spine"],
            "hand": tuple(finger[-3:] for finger in data["hand"]),
            "head": data["head"],
            "twist": (
                ("upperarm", "upperarm_twist_01", "upperarm_twist_02", "lowerarm"),
                ("hand", "lowerarm_twist_01", "lowerarm_twist_02", "lowerarm"),
                ("thigh", "thigh_twist_01", "thigh_twist_02", "calf"),
                ("foot", "calf_twist_01", "calf_twist_02", "calf"),
            ),
        }

    def rebuild_hierarchy():
        return {
            "arm": (
                ("upperarm", "upperarm_twist_01", "upperarm_twist_02", "lowerarm"),
                ("lowerarm", "lowerarm_twist_02", "lowerarm_twist_01", "hand"),
            ),
            "leg": (
                ("thigh", "thigh_twist_01", "thigh_twist_02", "calf"),
                ("calf", "calf_twist_02", "calf_twist_01", "foot"),
            ),
        }

    def cleanup():
        return {
            "spine_05": ("rz",),
            "upperarm": ("rx", "rz"),
            "hand": ("ry", "rz"),
            "thigh": ("ty",),
            "foot": ("rx",),
            "ball": ("tz",),
            **{f"{part}_twist_{i:02d}": ("ty", "tz", "rx", "ry", "rz")
               for part in ("upperarm", "lowerarm", "thigh", "calf")
               for i in (1, 2)},
        }


class ctrl_schema:

    def __init__(self):
        self.data = self.get()
        self.update_ctrl_schema()

    def get(self):
        return CTRL.copy()

    def update_ctrl_schema(self):
        scale = RIG.scene("scale") or 1.0
        result = {}
        for name, points in CTRL.items():
            if name == "color":
                result[name] = points
                continue
            scaled_points = []
            for point in points:
                if isinstance(point[0], tuple):
                    curve = []
                    for x, y, z in point:
                        curve.append((x * scale, y * scale, z * scale))
                    scaled_points.append(tuple(curve))
                else:
                    x, y, z = point
                    scaled_points.append((x * scale, y * scale, z * scale))
            result[name] = tuple(scaled_points)
        self.data.update(result)


UE5_SKELETON = {
    "arm": ("clavicle", "upperarm", "lowerarm", "hand"),
    "leg": ("thigh", "calf", "foot", "ball"),
    "hand": (("thumb_01", "thumb_02", "thumb_03"),
             ("index_metacarpal", "index_01", "index_02", "index_03"),
             ("middle_metacarpal", "middle_01", "middle_02", "middle_03"),
             ("ring_metacarpal", "ring_01", "ring_02", "ring_03"),
             ("pinky_metacarpal", "pinky_01", "pinky_02", "pinky_03"),),
    "spine": ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"),
    "head": ("neck_01", "neck_02", "head"),
}


CTRL = {
    "circle": (
        (0, -1.000,  0.000), (0, -0.707,  0.707),
        (0,  0.000,  1.000), (0,  0.707,  0.707),
        (0,  1.000,  0.000), (0,  0.707, -0.707),
        (0,  0.000, -1.000), (0, -0.707, -0.707),
    ),
    "pole_vector": (
        ((-5, 0, 0), (5, 0, 0)),
        ((0, -5, 0), (0, 5, 0)),
        ((0, 0, -5), (0, 0, 5)),
    ),
    "cube": (
        ((-5, -5, -5), (5, -5, -5)), ((5, -5, -5), (5, -5, 5)),
        ((5, -5, 5), (-5, -5, 5)), ((-5, -5, 5), (-5, -5, -5)),
        ((-5, 5, -5), (5, 5, -5)), ((5, 5, -5), (5, 5, 5)),
        ((5, 5, 5), (-5, 5, 5)), ((-5, 5, 5), (-5, 5, -5)),
        ((-5, -5, -5), (-5, 5, -5)), ((5, -5, -5), (5, 5, -5)),
        ((5, -5, 5), (5, 5, 5)), ((-5, -5, 5), (-5, 5, 5)),
    ),
    "flat_cube": (
        ((-1.98, -18, -18), (1.98, -18, -18)), ((1.98, -18, -18), (1.98, -18, 18)),
        ((1.98, -18, 18), (-1.98, -18, 18)), ((-1.98, -18, 18), (-1.98, -18, -18)),
        ((-1.98, 18, -18), (1.98, 18, -18)), ((1.98, 18, -18), (1.98, 18, 18)),
        ((1.98, 18, 18), (-1.98, 18, 18)), ((-1.98, 18, 18), (-1.98, 18, -18)),
        ((-1.98, -18, -18), (-1.98, 18, -18)), ((1.98, -18, -18), (1.98, 18, -18)),
        ((1.98, -18, 18), (1.98, 18, 18)), ((-1.98, -18, 18), (-1.98, 18, 18)),
    ),
    "ikfk_switch": (
        (-1.2,  3, 0), (1.2,  3, 0), (1.2,  1.2, 0), (3,  1.2, 0),
        (3, -1.2, 0), (1.2, -1.2, 0), (1.2, -3, 0), (-1.2, -3, 0),
        (-1.2, -1.2, 0), (-3, -1.2, 0), (-3,  1.2, 0), (-1.2,  1.2, 0),
        (-1.2,  3, 0),
    ),
    "half_circle": (
        (-1.000, 0, 0.000), (-0.707, 0, 0.707), (0.000, 0, 1.000),
        (0.707, 0, 0.707), (1.000, 0, 0.000),
    ),
    "clavicle": (
        (
            (1.375, -11.000, 0.000), (1.375, -7.778, 7.778),
            (1.375, 0.000, 11.000), (1.375, 7.778, 7.778),
            (1.375, 11.000, 0.000),
        ),
        (
            (1.375, 11.000, 0.000), (-1.375, 11.000, 0.000),
        ),
        (
            (-1.375, 11.000, 0.000), (-1.375, 7.778, 7.778),
            (-1.375, 0.000, 11.000), (-1.375, -7.778, 7.778),
            (-1.375, -11.000, 0.000),
        ),
        (
            (-1.375, -11.000, 0.000), (1.375, -11.000, 0.000),
        ),
    ),
    "color": {"red": 13, "blue": 6, "yellow": 17, "cyan": 18, }
}


RIG = rig()
CTRL_SCHEMA = ctrl_schema()
