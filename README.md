# Kanti Tiny Voice for Blender

Write a line on your timeline and hear it. A small English voice for Blender that speaks offline, 254 KB.

**[Hear it](https://kantiai.com/?utm_source=blender&utm_medium=listing)**: type a sentence and listen in your browser.

Good for animatics, timing a script before the actor comes, narrated tutorials and talking characters. The voice runs on your computer. There is no account, no API key and no network request when it speaks.

![The Kanti Tiny panel in Blender's video sequencer, with three text strips and their voices](preview.png)

## Quick start

1. In Blender open **Edit > Preferences > Get Extensions > Repositories > + > Add Remote Repository** and paste `https://kantiai.github.io/kanti-tts-blender/index.json`. Then search for "Kanti" and press **Install**. Blender tells you when there is a new version.
   Or drag [kanti_tiny-1.0.1.zip](https://github.com/kantiai/kanti-tts-blender/releases/latest/download/kanti_tiny-1.0.1.zip) into Blender.
2. In the video sequencer, press N and open the **Kanti Tiny** tab.
3. Add some text strips and press **Voice the Text Strips**.

## What it does

- **Voice the Text Strips** speaks the selected text strips, or all of them, each at its own place. **Fit Text to Voice** ends every caption when its line ends.
- **Add Voice at the Playhead** speaks one line at the current frame. It is in the Add menu too.
- **Lip-Sync Active Object** keys a mouth shape key from the loudness of the voice. Without shape keys it keys a custom property named `mouth_open`, which you can use in a driver.

The WAV files go into `kanti_audio` beside your project. A project that is not saved yet keeps them inside the `.blend` file.

From Python:

```python
import bpy, kanti_tts
bpy.context.scene.kanti_tiny.line = "Action! Camera rolling."
bpy.ops.kanti.speak_line()
kanti_tts.write_wav("line.wav", "Or make a file yourself.")
```

## What it needs

Blender 4.2 LTS or newer on macOS (Apple silicon and Intel), Windows x64 or Linux x64. English only.

## Tested

[Every change runs in the real Blender](.github/workflows/test.yml) 4.2, 4.5 and 5.3 on Linux, and 5.3 on macOS and Windows. On Linux the network is switched off for the test.

## Build from source

`sh build.sh` gets the voice from [PyPI](https://pypi.org/project/kanti-tts/), checks its SHA-256 and builds the extension with Blender's own tool.

## Licence

The add-on is GPL-3.0-or-later, as Blender asks. The voice is an unmodified Python wheel, [`kanti-tts`](https://pypi.org/project/kanti-tts/), under Apache-2.0.
