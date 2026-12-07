import sys
from pathlib import Path

SKILL_SCRIPT_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\.agents\skills\gemini-video\scripts")
sys.path.insert(0, str(SKILL_SCRIPT_DIR))

import gemini_video as gv  # noqa: E402

DRAFT_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\photoshop\drafts\20261207_cvn_newyear_kimono")


def main() -> int:
    # 1. Fix Kumagai kimono collar & skirt wrap to strict migi-mae (lowercase 'y' from viewer)
    print("[kumagai_fix] Fixing collar direction to strict migi-mae ('y' shape)...", flush=True)
    gv.generate_keyframe_image(
        prompt=(
            "Edit this exact kimono character image to fix ONLY the kimono collar and front panel wrapping direction to proper traditional Japanese 'migi-mae' (右前).\n"
            "STRICTLY KEEP IDENTICAL (DO NOT FLIP OR MIRROR THE CHARACTER):\n"
            "- Keep her exact face, sweeping bangs, hair ornaments on viewer's right side of her head, and her raised welcoming hand on the viewer's LEFT side completely unchanged.\n"
            "- Keep the exact 3D chibi figure render texture, lighting, colors, floral patterns, gold obi, feet, and pure solid white (#FFFFFF) background with full-body margin.\n"
            "EXACT FIX REQUIRED:\n"
            "- At the chest/neck above the obi, reverse ONLY the collar overlap so it forms a lowercase letter 'y' when viewed from the front: the collar descending from the viewer's RIGHT shoulder down toward the bottom-left MUST overlap ON TOP OF (in front of) the collar descending from the viewer's LEFT shoulder.\n"
            "- Below the obi, ensure any vertical front-panel overlap seam (okumi/uwamae) also wraps naturally from the viewer's RIGHT side over toward the viewer's LEFT side."
        ),
        output_path=DRAFT_DIR / "gen_kumagai_kimono_v2.png",
        model="gemini-nano-banana-2.1",
        reference_images=[str(DRAFT_DIR / "gen_kumagai_kimono.png")],
        aspect_ratio="3:4",
        image_size="2K",
        timeout_sec=240,
        dry_run=False,
    )
    print("[kumagai_fix] DONE", flush=True)

    # 2. Fix Airin lower kimono skirt overlap below the obi to match her already-correct 'y' collar
    print("[airin_fix] Aligning lower kimono skirt wrap below obi to strict migi-mae...", flush=True)
    gv.generate_keyframe_image(
        prompt=(
            "Edit this exact pink kimono character image to fix ONLY the lower kimono skirt overlap direction below the obi so it matches traditional Japanese 'migi-mae' (右前).\n"
            "STRICTLY KEEP IDENTICAL (DO NOT FLIP OR MIRROR THE CHARACTER):\n"
            "- Keep her exact face, small pink heart on viewer's right cheek, 'ω' mouth, white wing ear ornaments, twin-bun hairstyle, hagoita paddle held in the hand on viewer's LEFT side, heart obidome on the obi, sandals, and 3D chibi figure texture completely unchanged.\n"
            "- Keep her upper chest collar overlap above the obi EXACTLY as it already is (a proper lowercase 'y' where the collar from viewer's RIGHT shoulder overlaps on top of the collar from viewer's LEFT shoulder).\n"
            "EXACT FIX REQUIRED:\n"
            "- Below the obi ONLY, reverse the skirt front overlap (uwamae) so that the front kimono panel wraps from the viewer's RIGHT side over toward the viewer's LEFT side (the vertical/diagonal front hem edge should sit on the viewer's LEFT side of her skirt, consistent with the 'y' collar above the obi). Keep full body on pure solid white (#FFFFFF) background with generous margin."
        ),
        output_path=DRAFT_DIR / "gen_airin_kimono_v2.png",
        model="gemini-nano-banana-2.1",
        reference_images=[str(DRAFT_DIR / "gen_airin_kimono.png")],
        aspect_ratio="3:4",
        image_size="2K",
        timeout_sec=240,
        dry_run=False,
    )
    print("[airin_fix] DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
