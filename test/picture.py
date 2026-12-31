"""Makes preview.png: the real Blender window with the panel open."""
import sys

import bpy

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.kanti_tiny")
STORY = ["The kettle has finished.", "Your tea is ready.", "Mind the cup, it is hot."]
state = {"step": 0}


def area_of(kind):
    return [a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == kind]


def step():
    win = bpy.context.window_manager.windows[0]
    scene = win.scene
    if state["step"] == 0:
        bpy.context.preferences.view.show_splash = False
        bpy.ops.workspace.append_activate(idname="Video Editing", filepath=bpy.utils.system_resource("SCRIPTS") + "/startup/bl_app_templates_system/Video_Editing/startup.blend")
    elif state["step"] == 1:
        if hasattr(win.workspace, "sequencer_scene"):
            win.workspace.sequencer_scene = scene
        ed = scene.sequence_editor_create()
        strips = ed.strips if hasattr(ed, "strips") else ed.sequences
        for i, t in enumerate(STORY):
            try:
                s = strips.new_effect(name=t, type="TEXT", channel=1, frame_start=1 + i * 60, length=50)
            except TypeError:
                s = strips.new_effect(name=t, type="TEXT", channel=1, frame_start=1 + i * 60, frame_end=51 + i * 60)
            s.text, s.font_size = t, 90
        scene.kanti_tiny.fit_text = True
        scene.frame_end = 190
        scene.frame_set(20)
        area = max(area_of("SEQUENCE_EDITOR"), key=lambda a: a.width * (a.spaces.active.view_type == "SEQUENCER"))
        state["area"] = area
        area.spaces.active.show_region_ui = True
        with bpy.context.temp_override(window=win, area=area):
            print(bpy.ops.kanti.voice_text_strips())
        for s in strips:
            if s.type == "SOUND":
                s.show_waveform = True
    elif state["step"] == 2:
        area = state["area"]
        ui = next(r for r in area.regions if r.type == "UI")
        ui.active_panel_category = "Kanti Tiny"
        body = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=win, area=area, region=body):
            bpy.ops.sequencer.view_all()
    elif state["step"] == 4:
        bpy.ops.screen.screenshot(filepath=sys.argv[-1])
        bpy.ops.wm.quit_blender()
        return None
    state["step"] += 1
    return 2.0


bpy.app.timers.register(step, first_interval=3.0)
