"""Render a full track-run video from a generated .blend or ground-truth JSON.

Examples::

    # Open a saved track, then render (GUI or background)
    blender generated_tracks/FSAE_Track_Seed_1.blend --python run_track_video.py -- --output generated_tracks/videos/seed_1.mp4

    # Background preview (720p, faster)
    blender --background generated_tracks/FSAE_Track_Seed_1.blend --python run_track_video.py -- --resolution 1280x720 --samples 16 --speed 15

    # JSON only (no .blend): generate scene first, or use a .blend from the same seed
    blender --background --factory-startup --python run_generator.py -- --seed 1
    blender --background generated_tracks/FSAE_Track_Seed_1.blend --python run_track_video.py --
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _script_args() -> list[str]:
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1 :]
    if Path(sys.argv[0]).name.startswith("blender"):
        return []
    return sys.argv[1:]


def _parse_resolution(value: str) -> tuple[int, int]:
    if "x" not in value.lower():
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT, for example 1920x1080")
    width_text, height_text = value.lower().split("x", 1)
    return int(width_text), int(height_text)


def main() -> int:
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    parser = argparse.ArgumentParser(description="Render an FSAE full track-run chase video.")
    parser.add_argument("--seed", type=int, default=None, help="Track seed (uses scene/json if omitted).")
    parser.add_argument("--ground-truth", default="", help="Path to *_ground_truth.json (overrides --seed lookup).")
    parser.add_argument("--output", default="", help="Output .mp4 path. Default: generated_tracks/videos/...")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--speed", type=float, default=12.0, help="Constant speed along the run, in m/s.")
    parser.add_argument("--engine", default="BLENDER_EEVEE_NEXT", choices=("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"))
    parser.add_argument("--resolution", type=_parse_resolution, default=(1920, 1080))
    parser.add_argument("--samples", type=int, default=32, help="EEVEE TAA or Cycles samples.")
    parser.add_argument("--camera-back", type=float, default=6.0, help="Chase distance behind the path, in meters.")
    parser.add_argument("--camera-height", type=float, default=2.2, help="Camera height above ground, in meters.")
    parser.add_argument("--look-ahead", type=float, default=12.0, help="Look-at point ahead on the path, in meters.")
    parser.add_argument("--marker", action="store_true", help="Show a simple animated box on the racing line.")
    parser.add_argument("--setup-only", action="store_true", help="Keyframe the camera but do not render.")
    parser.add_argument("--write-blend", action="store_true", help="Save a .blend beside the video after setup.")
    args = parser.parse_args(_script_args())

    try:
        import bpy
    except ImportError:
        print("This script must run inside Blender.")
        print("Example: blender my_track.blend --python run_track_video.py --")
        return 1

    from fsae_env_generator.track_run_render import (
        default_video_path,
        load_payload,
        render_track_run_video,
        setup_track_run_animation,
    )

    payload = load_payload(args.seed, args.ground_truth or None)
    if args.setup_only:
        last = setup_track_run_animation(
            payload,
            fps=args.fps,
            speed_m_s=args.speed,
            camera_back_m=args.camera_back,
            camera_height_m=args.camera_height,
            look_ahead_m=args.look_ahead,
            show_marker=args.marker,
        )
        output = Path(args.output) if args.output else default_video_path(payload)
        if args.write_blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix(".blend")), compress=False)
        print(f"Track run animation ready: frames 1–{last}, length {payload.get('length_m')} m centerline.")
        return 0

    render_track_run_video(
        seed=args.seed,
        ground_truth_path=args.ground_truth or None,
        output_path=args.output or None,
        fps=args.fps,
        speed_m_s=args.speed,
        engine=args.engine,
        resolution_x=args.resolution[0],
        resolution_y=args.resolution[1],
        samples=args.samples,
        camera_back_m=args.camera_back,
        camera_height_m=args.camera_height,
        look_ahead_m=args.look_ahead,
        show_marker=args.marker,
        write_blend=args.write_blend,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())