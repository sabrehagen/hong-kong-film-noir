#!/usr/bin/env python3
"""Unified opt-in CLI for the Zero-Loss Freeze-Frame Pushed Tri-X 1600 B&W Camera Snapshot cut.

Strictly separate from the canonical 60.0 s (1,800-frame) main film timeline and `opus_build/render/final.sh`.
Invoke on demand against any rendered Cycles EXR sequence + `camera_timeline.json` to produce an
optional 60.733 s (1,822-frame) director's cut (or focused preview clip / 1080p still study).

Examples:
    # 1. Fetch & SHA-256 verify the 3 Sonniss GDC camera studio WAVs (one-time)
    python3 extras/camera_snapshot/apply_snapshot.py fetch-sfx

    # 2. Render 1080p Tri-X 1600 B&W inspection stills from a single f0906.exr
    python3 extras/camera_snapshot/apply_snapshot.py still \\
        --exr opus_build/stills/r27/exr/f0906.exr \\
        --out-dir renders/camera_snapshot/studies_r27

    # 3. End-to-end director's cut (1,822 frames / 60.733 s) from a full 1,800-frame EXR render
    python3 extras/camera_snapshot/apply_snapshot.py cut \\
        --exr-dir opus_build/stills/r20/motion/film \\
        --timeline docs/rounds/opus-r27/camera_timeline.json \\
        --out-dir renders/camera_snapshot/directors_cut

    # 4. Fast director's cut by splicing ONLY the 45 snapshot/dissolve frames onto a clean MP4 master
    python3 extras/camera_snapshot/apply_snapshot.py cut \\
        --exr-dir opus_build/stills/r20/motion/film \\
        --splice-mp4 opus_build/stills/r20_gate/opus-r20-full-film-60s.mp4 \\
        --timeline docs/rounds/opus-r27/camera_timeline.json \\
        --out-dir renders/camera_snapshot/directors_cut
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
OPUS_BUILD = REPO / "opus_build"

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(OPUS_BUILD) not in sys.path:
    sys.path.insert(0, str(OPUS_BUILD))

from core import vendor  # noqa: E402
from extras.camera_snapshot import (  # noqa: E402
    DISSOLVE_FRAMES,
    FLASH_FRAMES,
    HOLD_FRAMES,
    SNAP_FRAME,
)
from extras.camera_snapshot import audio as snap_audio  # noqa: E402


def blender_python() -> str:
    """Resolve the pinned Blender bundled Python (OpenImageIO + numpy) via core/vendor.py."""
    return vendor.python(vendor.blender())


def run_visual_subproc(subcmd: str, extra_args: list[str]) -> None:
    bpy = blender_python()
    cmd = [bpy, str(HERE / "visual.py"), subcmd, *extra_args]
    subprocess.run(cmd, check=True)


def encode_sequence_mp4(
    frames_dir: Path,
    audio_wav: Path,
    out_mp4: Path,
    start_frame: int,
    n_frames: int,
    audio_offset_s: float = 0.0,
    fps: int = 30,
    crf: int = 15,
) -> None:
    """Encode sequential JPEG frames + 48 kHz WAV into BT.709/sRGB H.264 MP4."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    dur_s = n_frames / float(fps)
    tmp_mp4 = out_mp4.with_suffix(".part.mp4")
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(fps),
        "-start_number", str(start_frame),
        "-i", str(frames_dir / "f%04d.jpg"),
        "-ss", f"{audio_offset_s:.6f}",
        "-t", f"{dur_s:.6f}",
        "-i", str(audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-frames:v", str(n_frames),
        "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709:flags=bicubic,format=yuv420p",
        "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "tv",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    subprocess.run(cmd, check=True)
    os.replace(tmp_mp4, out_mp4)
    print(f"[snapshot-encode] Wrote {out_mp4} ({n_frames} frames, {dur_s:.3f}s)")


def splice_onto_master_mp4(
    master_mp4: Path,
    snapshot_frames_dir: Path,
    audio_wav: Path,
    out_mp4: Path,
    snap_frame: int = SNAP_FRAME,
    flash_frames: int = FLASH_FRAMES,
    hold_frames: int = HOLD_FRAMES,
    dissolve_frames: int = DISSOLVE_FRAMES,
    total_src_frames: int = 1800,
    fps: int = 30,
    crf: int = 15,
) -> None:
    """Splice the rendered snapshot/dissolve segment onto an existing clean 1,800-frame MP4 master.

    Zero frames lost:
      [0:v] 0..(snap_frame - 1)                       -> src f0001..f0905 (905 frames)
      [1:v] out f0906..f(0906 + flash + hold + diss)  -> 45 frames (3 flash + 20 hold + 22 dissolve on src f0907..f0928)
      [0:v] (snap_frame + dissolve_frames)..total     -> src f0929..f1800 (872 frames)
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    pre_count = snap_frame - 1
    seg_count = flash_frames + hold_frames + dissolve_frames
    post_start = snap_frame + dissolve_frames  # 0-based frame index of src f0929 is 928
    out_frames = pre_count + seg_count + (total_src_frames - post_start)

    tmp_mp4 = out_mp4.with_suffix(".part.mp4")
    fc = (
        f"[0:v]trim=start_frame=0:end_frame={pre_count},setpts=PTS-STARTPTS,format=yuv420p[v0];"
        f"[1:v]trim=start_frame=0:end_frame={seg_count},setpts=PTS-STARTPTS,"
        f"scale=in_range=pc:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709:flags=bicubic,format=yuv420p[v1];"
        f"[0:v]trim=start_frame={post_start}:end_frame={total_src_frames},setpts=PTS-STARTPTS,format=yuv420p[v2];"
        f"[v0][v1][v2]concat=n=3:v=1:a=0,fps={fps}[vout]"
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(master_mp4),
        "-framerate", str(fps), "-start_number", str(snap_frame),
        "-i", str(snapshot_frames_dir / "f%04d.jpg"),
        "-i", str(audio_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "2:a:0",
        "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "tv",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    subprocess.run(cmd, check=True)
    os.replace(tmp_mp4, out_mp4)
    print(f"[snapshot-splice] Wrote {out_mp4} ({out_frames} frames, {out_frames / fps:.3f}s)")


def cmd_fetch_sfx(args: argparse.Namespace) -> None:
    snap_audio.fetch_sfx(args.sfx_dir, check_only=args.check)


def cmd_still(args: argparse.Namespace) -> None:
    extra = ["--exr", args.exr, "--out-dir", args.out_dir, "--snap-frame", str(args.snap_frame)]
    if args.exposure:
        extra += ["--exposure", args.exposure]
    run_visual_subproc("still", extra)


def cmd_visual(args: argparse.Namespace) -> None:
    extra = [
        "--exr-dir", args.exr_dir,
        "--out-dir", args.out_dir,
        "--src-start", str(args.src_start),
        "--src-end", str(args.src_end),
        "--snap-frame", str(args.snap_frame),
        "--flash-frames", str(args.flash_frames),
        "--hold-frames", str(args.hold_frames),
        "--dissolve-frames", str(args.dissolve_frames),
        "--grain", str(args.grain),
        "--flash-strength", str(args.flash_strength),
        "--workers", str(args.workers),
    ]
    if args.exposure:
        extra += ["--exposure", args.exposure]
    run_visual_subproc("sequence", extra)


def cmd_audio(args: argparse.Namespace) -> None:
    import json

    inserted = (args.flash_frames + args.hold_frames) - 1
    if args.sfx_only:
        snap_t = snap_audio.seconds(args.snap_frame, 30.0)
        cam_sfx, _, info = snap_audio.build_camera_snapshot_sfx(
            sfx_dir=args.sfx_dir, snap_t=snap_t, auto_fetch=args.fetch_sfx
        )
        import numpy as np
        import soundfile as sf

        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), np.clip(cam_sfx, -0.98, 0.98), snap_audio.SR, subtype="PCM_24")
        print(f"[snapshot-audio] Wrote isolated camera SFX to {out}: {json.dumps(info)}")
        return

    tl_raw = json.loads(Path(args.timeline).read_text())
    snap_audio.build_freeze_audio_master(
        tl_raw=tl_raw,
        out_path=Path(args.out),
        sfx_dir=args.sfx_dir,
        snap_frame=args.snap_frame,
        inserted_frames=inserted,
        audio_builder=args.audio_builder,
        base_audio_path=Path(args.base_audio) if args.base_audio else None,
        vo_engine=args.vo_engine,
        vo_gain_db=args.vo_gain_db,
        sfx_gain=args.sfx_gain,
        isolated_out=Path(args.isolated) if args.isolated else None,
        auto_fetch_sfx=args.fetch_sfx,
    )


def cmd_cut(args: argparse.Namespace) -> None:
    import json

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames_trix1600"
    audio_wav = out_dir / "mix_noir_snapshot_trix1600.wav"
    isolated_wav = out_dir / "sfx_camera_shutter_flash_only.wav"
    out_mp4 = Path(args.out_mp4) if args.out_mp4 else (out_dir / "film_snapshot_trix1600.mp4")

    inserted = (args.flash_frames + args.hold_frames) - 1

    # 1. Visual frames (either only the snapshot/dissolve window for --splice-mp4, or full [src_start..src_end])
    if args.splice_mp4:
        vis_start = args.snap_frame
        vis_end = args.snap_frame + args.dissolve_frames
    else:
        vis_start = args.src_start
        vis_end = args.src_end

    vis_args = [
        "--exr-dir", args.exr_dir,
        "--out-dir", str(frames_dir),
        "--src-start", str(vis_start),
        "--src-end", str(vis_end),
        "--snap-frame", str(args.snap_frame),
        "--flash-frames", str(args.flash_frames),
        "--hold-frames", str(args.hold_frames),
        "--dissolve-frames", str(args.dissolve_frames),
        "--grain", str(args.grain),
        "--flash-strength", str(args.flash_strength),
        "--workers", str(args.workers),
    ]
    if args.exposure:
        vis_args += ["--exposure", args.exposure]
    run_visual_subproc("sequence", vis_args)

    # 2. Frame-locked time-shifted soundtrack
    tl_raw = json.loads(Path(args.timeline).read_text())
    snap_audio.build_freeze_audio_master(
        tl_raw=tl_raw,
        out_path=audio_wav,
        sfx_dir=args.sfx_dir,
        snap_frame=args.snap_frame,
        inserted_frames=inserted,
        audio_builder=args.audio_builder,
        base_audio_path=Path(args.base_audio) if args.base_audio else None,
        vo_engine=args.vo_engine,
        vo_gain_db=args.vo_gain_db,
        sfx_gain=args.sfx_gain,
        isolated_out=isolated_wav,
        auto_fetch_sfx=args.fetch_sfx,
    )

    # 3. Encode MP4
    fps = int(round(float(tl_raw.get("fps", 30))))
    if args.splice_mp4:
        splice_onto_master_mp4(
            master_mp4=Path(args.splice_mp4),
            snapshot_frames_dir=frames_dir,
            audio_wav=audio_wav,
            out_mp4=out_mp4,
            snap_frame=args.snap_frame,
            flash_frames=args.flash_frames,
            hold_frames=args.hold_frames,
            dissolve_frames=args.dissolve_frames,
            total_src_frames=int(tl_raw.get("frames", 1800)),
            fps=fps,
            crf=args.crf,
        )
    else:
        n_out = (args.src_end - args.src_start + 1) + inserted
        offset_s = snap_audio.seconds(args.src_start, fps)
        encode_sequence_mp4(
            frames_dir=frames_dir,
            audio_wav=audio_wav,
            out_mp4=out_mp4,
            start_frame=args.src_start,
            n_frames=n_out,
            audio_offset_s=offset_s,
            fps=fps,
            crf=args.crf,
        )


def _add_timing_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--snap-frame", type=int, default=SNAP_FRAME)
    p.add_argument("--flash-frames", type=int, default=FLASH_FRAMES)
    p.add_argument("--hold-frames", type=int, default=HOLD_FRAMES)
    p.add_argument("--dissolve-frames", type=int, default=DISSOLVE_FRAMES)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Optional Zero-Loss Freeze-Frame Pushed Tri-X 1600 B&W Camera Snapshot post-production CLI"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch-sfx", help="Download & SHA-256 verify the 3 Sonniss GDC camera SFX WAVs")
    p_fetch.add_argument("--sfx-dir", default=str(snap_audio.default_sfx_dir()))
    p_fetch.add_argument("--check", action="store_true", help="Offline SHA-256 verification only")
    p_fetch.set_defaults(func=cmd_fetch_sfx)

    p_still = sub.add_parser("still", help="Render 1080p Tri-X 1600 B&W still study from f0906.exr")
    p_still.add_argument("--exr", required=True)
    p_still.add_argument("--out-dir", required=True)
    p_still.add_argument("--exposure", default=None)
    p_still.add_argument("--snap-frame", type=int, default=SNAP_FRAME)
    p_still.set_defaults(func=cmd_still)

    p_vis = sub.add_parser("visual", help="Render freeze-frame Pushed Tri-X 1600 B&W JPEG sequence")
    p_vis.add_argument("--exr-dir", required=True)
    p_vis.add_argument("--out-dir", required=True)
    p_vis.add_argument("--src-start", type=int, default=1)
    p_vis.add_argument("--src-end", type=int, default=1800)
    p_vis.add_argument("--exposure", default=None)
    p_vis.add_argument("--grain", type=float, default=0.048)
    p_vis.add_argument("--flash-strength", type=float, default=1.0)
    p_vis.add_argument("--workers", type=int, default=16)
    _add_timing_args(p_vis)
    p_vis.set_defaults(func=cmd_visual)

    p_aud = sub.add_parser("audio", help="Render frame-locked 60.733 s audio master (or isolated camera SFX)")
    p_aud.add_argument("--timeline", default=None)
    p_aud.add_argument("--out", required=True)
    p_aud.add_argument("--sfx-dir", default=str(snap_audio.default_sfx_dir()))
    p_aud.add_argument("--fetch-sfx", action="store_true")
    p_aud.add_argument("--sfx-only", action="store_true")
    p_aud.add_argument("--isolated", default=None)
    p_aud.add_argument("--audio-builder", default="auto")
    p_aud.add_argument("--base-audio", default=None)
    p_aud.add_argument("--vo-engine", default="elevenlabs", choices=("elevenlabs", "qwen3", "kokoro"))
    p_aud.add_argument("--vo-gain-db", type=float, default=1.5)
    p_aud.add_argument("--sfx-gain", type=float, default=1.15)
    _add_timing_args(p_aud)
    p_aud.set_defaults(func=cmd_audio)

    p_cut = sub.add_parser("cut", help="End-to-end director's cut (visual + time-shifted audio + H.264 MP4)")
    p_cut.add_argument("--exr-dir", required=True, help="Directory of rendered Cycles EXRs (f0001.exr..f1800.exr)")
    p_cut.add_argument("--timeline", required=True, help="Path to camera_timeline.json")
    p_cut.add_argument("--out-dir", required=True, help="Output directory (frames, WAV, MP4)")
    p_cut.add_argument("--out-mp4", default=None, help="Optional explicit MP4 path")
    p_cut.add_argument("--splice-mp4", default=None, help="Optional existing clean 1,800-frame MP4 master to splice onto")
    p_cut.add_argument("--src-start", type=int, default=1)
    p_cut.add_argument("--src-end", type=int, default=1800)
    p_cut.add_argument("--exposure", default=None)
    p_cut.add_argument("--grain", type=float, default=0.048)
    p_cut.add_argument("--flash-strength", type=float, default=1.0)
    p_cut.add_argument("--workers", type=int, default=16)
    p_cut.add_argument("--sfx-dir", default=str(snap_audio.default_sfx_dir()))
    p_cut.add_argument("--fetch-sfx", action="store_true")
    p_cut.add_argument("--audio-builder", default="auto")
    p_cut.add_argument("--base-audio", default=None)
    p_cut.add_argument("--vo-engine", default="elevenlabs", choices=("elevenlabs", "qwen3", "kokoro"))
    p_cut.add_argument("--vo-gain-db", type=float, default=1.5)
    p_cut.add_argument("--sfx-gain", type=float, default=1.15)
    p_cut.add_argument("--crf", type=int, default=15)
    _add_timing_args(p_cut)
    p_cut.set_defaults(func=cmd_cut)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
