

import importlib
import sys
import shiboken6
from PySide6 import QtWidgets
import maya.OpenMayaUI as omui
from maya.app.general.mayaMixin import MayaQWidgetDockableMixin

ROOT = r"C:\Users\huang\Desktop\auto_rig"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if True:
    import ui.main as main_ui
    import data.dev as dev
importlib.reload(dev)


class MySquareUI(MayaQWidgetDockableMixin, QtWidgets.QDialog):

    def __init__(self):
        super().__init__(get_maya_window())
        self.setWindowTitle("Auto Rig & Animation Toolkit")
        self.resize(300, 500)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel(
            "Rigging & Retargeting & Root Motion"))
        layout.addLayout(main_ui.body_auto_rig())
        layout.addLayout(main_ui.rig_tool())
        layout.addLayout(main_ui.ctrl_tool())
        layout.addLayout(main_ui.skin_weight())
        layout.addLayout(main_ui.reload_scene())
        layout.addStretch()


def get_maya_window():
    ptr = omui.MQtUtil.mainWindow()
    return shiboken6.wrapInstance(int(ptr), QtWidgets.QWidget)


def show_ui():
    show_ui.instance = MySquareUI()
    show_ui.instance.show(dockable=True)
    return show_ui.instance


dev.reload_all()
show_ui()
