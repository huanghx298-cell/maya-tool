

from PySide6 import QtCore, QtGui, QtWidgets
import rig.main as main


def body_auto_rig():

    def content():
        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(SelectionEditor())
        layout.addWidget(button("Setup Skeleton", main.AutoRig.setup_skeleton))
        layout.addWidget(button("Orient Skeleton", main.AutoRig.orient_skeleton))
        layout.addWidget(button("Mirror Skeleton", main.AutoRig.mirror_skeleton))
        layout.addWidget(button("Build Ctrl", main.AutoRig.build_all_ctrls))
        layout.addWidget(button("Build Rig", main.AutoRig.body_auto))
        return layout

    layout = QtWidgets.QVBoxLayout()
    layout.addLayout(fold_header("Body Auto Rig", content()))
    return layout


def rig_tool():

    def content():
        layout = QtWidgets.QVBoxLayout()
        orient_row = QtWidgets.QHBoxLayout()
        rename_row = QtWidgets.QHBoxLayout()
        orient_row.addWidget(button("Flip Orient", lambda: main.RigTool.joint_orient(flip=True)))
        orient_row.addWidget(button("Orient Joint", main.RigTool.joint_orient))
        rename_row.addWidget(button("Suffix_l", lambda: main.RigTool.rename_joint("l")))
        rename_row.addWidget(button("Suffix_r", lambda: main.RigTool.rename_joint("r")))
        layout.addLayout(orient_row)
        layout.addLayout(rename_row)
        layout.addWidget(button("Offset Parent", main.RigTool.opm_parent))
        layout.addWidget(button("Add Space Switch", main.RigTool.add_space_switch))
        layout.addWidget(button("Add Corrective Joint", main.RigTool.create_corrective_joints))
        layout.addWidget(button("Set Corrective Joint", main.RigTool.set_corrective_joints))
        return layout

    layout = QtWidgets.QVBoxLayout()
    layout.addLayout(fold_header("Rig Tool", content()))
    return layout


def ctrl_tool():

    def content():
        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(button("Mirror Ctrl", main.CtrlTool.mirror_ctrl))
        layout.addWidget(button("Cube", main.CtrlTool.create_cube))
        row = QtWidgets.QHBoxLayout()
        row.addWidget(button("Red", lambda: main.CtrlTool.set_color("red")))
        row.addWidget(button("Blue", lambda: main.CtrlTool.set_color("blue")))
        row.addWidget(button("Yellow", lambda: main.CtrlTool.set_color("yellow")))
        layout.addLayout(row)
        return layout

    layout = QtWidgets.QVBoxLayout()
    layout.addLayout(fold_header("Ctrl Tool", content()))
    return layout


def skin_weight():

    def content():
        layout = QtWidgets.QHBoxLayout()
        layout.addWidget(button("Save", lambda: main.save_skin_weight()))
        layout.addWidget(button("Load", lambda: main.save_skin_weight(False)))
        return layout

    layout = QtWidgets.QVBoxLayout()
    layout.addLayout(fold_header("Skin Weight", content()))
    return layout


def reload_scene():
    main.scene.reload_scene()
    layout = QtWidgets.QVBoxLayout()
    layout.addLayout(section_header("System"))
    layout.addWidget(button("Reload Scene", main.scene.reload_scene))
    return layout


def fold_header(text, content_layout):

    def fold_button(text):

        def toggle(checked, btn):
            content.setVisible(checked)
            btn.setArrowType(QtCore.Qt.DownArrow if checked
                             else QtCore.Qt.RightArrow)

        btn = QtWidgets.QToolButton()
        btn.setText(text)
        btn.setCheckable(True)
        btn.setChecked(True)
        btn.setArrowType(QtCore.Qt.DownArrow)
        btn.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                          QtWidgets.QSizePolicy.Fixed)
        btn.setStyleSheet("""QToolButton {text-align: left;
        padding: 6px 8px;border: none;background-color: #626262;
        font-weight: bold;}""")
        btn.toggled.connect(lambda checked: toggle(checked, btn))
        return btn

    content = QtWidgets.QWidget()
    content.setLayout(content_layout)

    layout = QtWidgets.QVBoxLayout()
    layout.addWidget(fold_button(text))
    layout.addWidget(content)
    return layout


def section_header(text):
    layout = QtWidgets.QHBoxLayout()
    line_left = QtWidgets.QFrame()
    label = QtWidgets.QLabel(f"{text}")
    line_right = QtWidgets.QFrame()
    for line in (line_left, line_right):
        line.setFrameShape(QtWidgets.QFrame.HLine)
        line.setFixedHeight(1.75)
        line.setStyleSheet("background-color: #B2B2B2;")
    layout.addWidget(line_left, 1)
    layout.addWidget(label)
    layout.addWidget(line_right, 1)
    return layout


def button(text, callback):
    btn = QtWidgets.QPushButton(text)
    btn.clicked.connect(callback)
    return btn


class SelectionEditor(QtWidgets.QWidget):

    presets = (
        "Main Mesh", "Spine", "Arm", "Leg", "Foot", "Hand",
        "Tail", "Neck")

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        self.rows = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self.rows)
        layout.addLayout(self.dropdown())
        self.reload()

    def dropdown(self):
        layout = QtWidgets.QHBoxLayout()
        self.box = QtWidgets.QComboBox()
        self.box.addItem("...")
        self.box.addItems(main.data.RIG.set_scene())
        self.box.setCurrentText(main.data.RIG.scene_name)
        self.box.setEditable(True)
        self.box.setFixedHeight(36)
        btn_set = QtWidgets.QPushButton("Set")
        btn_add = QtWidgets.QPushButton("+")
        btn_set.setStyleSheet("QPushButton { padding: 2px 4px; }")
        btn_add.setStyleSheet("QPushButton { padding: 2px 4px; }")
        btn_set.setFixedHeight(36)
        btn_add.setFixedHeight(36)
        layout.addWidget(self.box, 4)
        layout.addWidget(btn_set, 1)
        layout.addWidget(btn_add, 1)
        btn_set.clicked.connect(self.set_scene)
        btn_add.clicked.connect(lambda: self.show_presets(btn_add))
        return layout

    def set_scene(self):
        scene = self.box.currentText().strip()
        if not scene or scene == "...":
            return
        main.data.RIG.set_scene(scene)
        if self.box.findText(scene) == -1:
            self.box.addItem(scene)
        self.box.setCurrentText(scene)
        self.box.clearFocus()
        self.reload()

    def clear(self):
        while self.rows.count():
            item = self.rows.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def reload(self):
        self.clear()
        for key in main.data.RIG.scene("key"):
            if key.rsplit("_", 1)[0] in self.presets:
                self.add_row(key)

    def add_row(self, key, new=False):
        if new:
            keys = [self.rows.itemAt(i).widget().key
                    for i in range(self.rows.count())]
            i = 0
            while f"{key}_{i:02d}" in keys:
                i += 1
            key = f"{key}_{i:02d}"
        self.rows.addWidget(SelectionRow(key))

    def show_presets(self, button):
        menu = QtWidgets.QMenu(button)
        for key in self.presets:
            menu.addAction(key, lambda checked=False, key=key: self.add_row(key, True))
        menu.exec(button.mapToGlobal(QtCore.QPoint(0, button.height())))


class SelectionRow(QtWidgets.QWidget):

    def __init__(self, key=None):
        super().__init__()
        self.key = key
        layout = QtWidgets.QHBoxLayout(self)
        self.field = QtWidgets.QLineEdit()
        self.button = QtWidgets.QPushButton(key if key else "Set")
        layout.setContentsMargins(0, 0, 0, 0)
        self.field.setFixedHeight(36)
        self.button.setFixedHeight(36)
        self.field.setPlaceholderText("No objects selected")
        self.field.setReadOnly(True)
        layout.addWidget(self.field)
        layout.addWidget(self.button)
        self.button.clicked.connect(self.save)
        self.load()

    def save(self):
        if not self.key:
            return
        objects = main.save_selection(self.key)
        self.field.setText(", ".join(obj.split("|")[-1] for obj in objects))

    def load(self):
        if not self.key:
            return
        objects = main.save_selection(self.key, False)
        self.field.setText(", ".join(obj.split("|")[-1] for obj in objects))
