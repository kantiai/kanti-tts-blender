"""Runs inside the real Blender with the extension installed. See .github/workflows/test.yml."""
import os
import sys
import wave

import bpy

here = os.path.dirname(os.path.abspath(__file__))
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.kanti_tiny")
import kanti_tts  # noqa: E402  the wheel, installed by Blender

assert "wheels" not in kanti_tts.__file__ and "extensions" in kanti_tts.__file__, kanti_tts.__file__


def fnv(pcm):
    h = 2166136261
    for b in pcm.tobytes():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def lines(name):
    with open(os.path.join(here, name), encoding="utf-8") as f:
        return [x.strip() for x in f if x.strip()]


for i, (text, want) in enumerate(zip(lines("sentences.txt"), lines("expected.txt"), strict=True), 1):
    pcm = kanti_tts.say(text)
    assert f"{i} {len(pcm)} {fnv(pcm)}" == want, f"sentence {i} is different"
print("50 of 50 sentences match, sample for sample")

scene = bpy.context.scene
scene.render.fps = 24
bpy.ops.mesh.primitive_cube_add()
face = bpy.context.active_object
face.shape_key_add(name="Basis")
face.shape_key_add(name="Mouth")
if hasattr(bpy.context, "sequencer_scene") and bpy.context.workspace:
    bpy.context.workspace.sequencer_scene = scene
editor = scene.sequence_editor_create()
strips = editor.strips if hasattr(editor, "strips") else editor.sequences


def text_strip(name, text, channel, start, length):
    try:
        s = strips.new_effect(name=name, type="TEXT", channel=channel, frame_start=start, length=length)
    except TypeError:
        s = strips.new_effect(name=name, type="TEXT", channel=channel, frame_start=start, frame_end=start + length)
    s.text = text
    s.select = True
    return s


STORY = ["The kettle has finished.", "Your tea is ready.", "Mind the cup, it is hot."]
texts = [text_strip(f"Line {i + 1}", t, 1, 10 + i * 60, 50) for i, t in enumerate(STORY)]
settings = scene.kanti_tiny
settings.lipsync = True
settings.fit_text = True
assert bpy.ops.kanti.voice_text_strips() == {"FINISHED"}


def edge(s, side):
    return int(getattr(s, side + "_handle") if hasattr(s, side + "_handle") else getattr(s, "frame_final_start" if side == "left" else "frame_final_end"))


sounds = sorted((s for s in strips if s.type == "SOUND"), key=lambda s: edge(s, "left"))
assert [edge(s, "left") for s in sounds] == [10, 70, 130], "a voice does not start with its text"
assert [edge(s, "right") for s in sounds] == [edge(t, "right") for t in texts], "the text does not end with the voice"
assert all(s.sound.packed_file for s in sounds), "an unsaved project must keep its sounds"
keys = face.data.shape_keys
key = keys.key_blocks["Mouth"]
curve = []
for frame in range(1, 200):
    scene.frame_set(frame)
    curve.append(key.value)
assert max(curve) > 0.6 and curve[2] == 0 and curve[60] == 0, "the mouth does not follow the voice"

# A line at the playhead goes to a free channel, never on top of another strip.
scene.frame_set(12)
settings.line = "One more thing."
assert bpy.ops.kanti.speak_line() == {"FINISHED"}
extra = next(s for s in strips if s.type == "SOUND" and s.name.startswith("One more"))
assert extra.channel == 3, extra.channel
settings.line = "   "
assert bpy.ops.kanti.speak_line() == {"CANCELLED"}

# A saved project gets its files beside it.
project = os.path.join(sys.argv[-1], "Jürgen's film.blend")
bpy.ops.wm.save_as_mainfile(filepath=project)
settings.line = "Saved."
assert bpy.ops.kanti.speak_line() == {"FINISHED"}
path = os.path.join(sys.argv[-1], "kanti_audio", "saved-01.wav")
with wave.open(path) as w:
    assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (24000, 1, 2)

# The sound is in the finished film.
scene.frame_start, scene.frame_end = 1, 200
mix = os.path.join(sys.argv[-1], "mix.wav")
bpy.ops.sound.mixdown(filepath=mix, container="WAV", codec="PCM", format="S16")
assert os.path.getsize(mix) > 200000

bpy.ops.preferences.addon_disable(module="bl_ext.user_default.kanti_tiny")
assert not hasattr(bpy.types.Scene, "kanti_tiny")
print(f"PASS in Blender {bpy.app.version_string}")
