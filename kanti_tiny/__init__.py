# SPDX-FileCopyrightText: 2026 Kanti AI
# SPDX-License-Identifier: GPL-3.0-or-later
"""Kanti Tiny Voice: speech for the lines on your timeline, and lip-sync keys from its loudness."""
import os
import re
import sys
import tempfile
import wave

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

import kanti_tts  # The wheel that comes with this extension.

from .lipsync import mouth_curve


def edited_scene(context):
    """Blender 5 can show another scene in the sequencer than in the 3D view."""
    return getattr(context, "sequencer_scene", None) or context.scene


def strips_of(scene):
    editor = scene.sequence_editor or scene.sequence_editor_create()
    return editor.strips if hasattr(editor, "strips") else editor.sequences


def first_frame(strip):
    return int(strip.left_handle if hasattr(strip, "left_handle") else strip.frame_final_start)


def last_frame(strip):
    return int(strip.right_handle if hasattr(strip, "right_handle") else strip.frame_final_end)


def set_last_frame(strip, frame):
    setattr(strip, "right_handle" if hasattr(strip, "right_handle") else "frame_final_end", frame)


def free_channel(strips, wanted, start, end):
    """The first channel from WANTED up where nothing is in the way."""
    taken = {s.channel for s in strips if first_frame(s) < end and last_frame(s) > start}
    return next((c for c in range(wanted, 129) if c not in taken), wanted)


def wav_path(text):
    saved = bpy.data.filepath
    folder = os.path.join(os.path.dirname(saved) if saved else tempfile.mkdtemp(prefix="kanti-"), "kanti_audio")
    os.makedirs(folder, exist_ok=True)
    name = re.sub(r"[^a-z0-9]+", "-", text.lower())[:32].strip("-") or "line"
    n = 1
    while os.path.exists(os.path.join(folder, f"{name}-{n:02d}.wav")):
        n += 1
    return os.path.join(folder, f"{name}-{n:02d}.wav")


def key_mouth(obj, curve, start, shape_key):
    """Key a shape key when the object has one, or else the custom property "mouth_open"."""
    keys = obj.data.shape_keys.key_blocks if obj.type == "MESH" and obj.data.shape_keys else None
    key = keys.get(shape_key) or (keys[1] if len(keys) > 1 else None) if keys else None
    if key is None:
        obj["mouth_open"] = 0.0
    for i, value in enumerate(curve):
        if key is not None:
            key.value = value
            key.keyframe_insert("value", frame=start + i)
        else:
            obj["mouth_open"] = value
            obj.keyframe_insert('["mouth_open"]', frame=start + i)


def voice_line(context, text, start):
    """Speak TEXT into a sound strip that begins at frame START. Returns the strip."""
    scene = edited_scene(context)
    props = scene.kanti_tiny
    strips = strips_of(scene)
    pcm = kanti_tts.say(" ".join(text.split()))
    if sys.byteorder == "big":
        pcm.byteswap()
    path = wav_path(text)
    with wave.open(path, "wb") as out:
        out.setparams((1, 2, kanti_tts.sample_rate, 0, "NONE", ""))
        out.writeframes(pcm.tobytes())
    fps = scene.render.fps / scene.render.fps_base
    frames = int(len(pcm) / kanti_tts.sample_rate * fps) + 1
    strip = strips.new_sound(name=text[:40], filepath=path, frame_start=start,
                             channel=free_channel(strips, props.channel, start, start + frames))
    if not bpy.data.filepath:
        strip.sound.pack()  # There is no project folder yet, so keep the sound inside the file.
    if props.lipsync and context.active_object:
        key_mouth(context.active_object, mouth_curve(pcm, kanti_tts.sample_rate, fps, props.smoothing), start, props.shape_key)
    return strip


class KANTI_OT_voice_text_strips(bpy.types.Operator):
    bl_idname = "kanti.voice_text_strips"
    bl_label = "Voice the Text Strips"
    bl_description = "Speak the selected text strips, or all of them when none is selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = edited_scene(context)
        texts = [s for s in strips_of(scene) if s.type == "TEXT" and s.text.strip()]
        texts = [s for s in texts if s.select] or texts
        if not texts:
            self.report({"WARNING"}, "Add a text strip and write a line in it first")
            return {"CANCELLED"}
        done, silent = 0, []
        for strip in sorted(texts, key=first_frame):
            try:
                sound = voice_line(context, strip.text, first_frame(strip))
            except kanti_tts.TextError:
                silent.append(strip.name)
                continue
            done += 1
            if scene.kanti_tiny.fit_text:
                set_last_frame(strip, last_frame(sound))
        if silent:
            self.report({"WARNING"}, f"No English text to speak in: {', '.join(silent)}")
        else:
            self.report({"INFO"}, f"Voiced {done} text strip{'s' * (done != 1)}")
        return {"FINISHED"} if done else {"CANCELLED"}


class KANTI_OT_speak_line(bpy.types.Operator):
    bl_idname = "kanti.speak_line"
    bl_label = "Add Voice at the Playhead"
    bl_description = "Speak the line and put it at the current frame"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = edited_scene(context)
        try:
            voice_line(context, scene.kanti_tiny.line, scene.frame_current)
        except kanti_tts.TextError:
            self.report({"WARNING"}, "Write an English line first")
            return {"CANCELLED"}
        return {"FINISHED"}


class KantiTinySettings(bpy.types.PropertyGroup):
    line: StringProperty(name="Line", description="An English sentence", default="Welcome to the show.")
    channel: IntProperty(name="Channel", description="The voice goes here, or in the next free channel above", default=2, min=1, max=128)
    fit_text: BoolProperty(name="Fit Text to Voice", description="End each text strip where its voice ends", default=False)
    lipsync: BoolProperty(name="Lip-Sync Active Object", description="Key the mouth of the active object from the loudness", default=False)
    shape_key: StringProperty(name="Shape Key", description="The mouth shape key. Empty: the first one, or a custom property named mouth_open")
    smoothing: FloatProperty(name="Smoothing", description="Softer mouth movement", default=0.35, min=0.0, max=0.9)


class KANTI_PT_sequencer(bpy.types.Panel):
    bl_label = "Kanti Tiny Voice"
    bl_space_type = "SEQUENCE_EDITOR"
    bl_region_type = "UI"
    bl_category = "Kanti Tiny"

    @classmethod
    def poll(cls, context):
        return context.space_data.view_type in {"SEQUENCER", "SEQUENCER_PREVIEW"}

    def draw(self, context):
        props = edited_scene(context).kanti_tiny
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.operator("kanti.voice_text_strips", icon="FONT_DATA")
        layout.prop(props, "fit_text")
        layout.separator()
        layout.prop(props, "line")
        layout.operator("kanti.speak_line", icon="PLAY_SOUND")
        layout.separator()
        layout.prop(props, "channel")
        layout.prop(props, "lipsync")
        if props.lipsync:
            layout.prop(props, "shape_key")
            layout.prop(props, "smoothing")


def add_menu(self, _context):
    self.layout.separator()
    self.layout.operator("kanti.speak_line", text="Kanti Tiny Voice", icon="PLAY_SOUND")


classes = (KantiTinySettings, KANTI_OT_voice_text_strips, KANTI_OT_speak_line, KANTI_PT_sequencer)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.kanti_tiny = PointerProperty(type=KantiTinySettings)
    bpy.types.SEQUENCER_MT_add.append(add_menu)


def unregister():
    bpy.types.SEQUENCER_MT_add.remove(add_menu)
    del bpy.types.Scene.kanti_tiny
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
