# Scientific and media outputs

The run bundle holds full-resolution scientific samples, NPZ without pickle, decimal-roundtrip CSV, explicit units/frame/epoch, status, diagnostics, events and SHA-256 file inventory. SVG/PNG use Matplotlib Agg and the same CPU camera as the desktop. MP4 stages actual trajectory frames, uses a fixed scientific time mapping, includes a source/epoch footer and validates decoded frame count, dimensions, duration and timestamps via FFprobe. Dynamics markers use labeled linear display interpolation; sky uses nearest actual angular sample. Encoding is local, with subprocess argument arrays and no shell.

The initial exchange envelopes have independent local readers; live integration with sibling repositories has not been verified. AetherMathStudio descriptors are data, not executable expressions. No claim of operational navigation.

Required release export gate: 12 seconds, 1920×1080, 30 fps on each reference OS, plus first/middle/last-frame review. The scoped test uses a smaller real movie; it does not qualify the full release gate.
