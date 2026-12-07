import json
import sys
from pathlib import Path

SKILL_SCRIPT_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\.agents\skills\gemini-video\scripts")
sys.path.insert(0, str(SKILL_SCRIPT_DIR))

import gemini_video as gv  # noqa: E402

DRAFT_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\photoshop\drafts\20261207_cvn_newyear_kimono")

MODELS_TO_TRY = [
    "gemini-nano-banana-2.1",
    "gemini-3-pro-image",
    "gemini-2.5-flash-image",
]

SIZES_TO_TRY = ["2K", "1K", None]


def generate_with_fallback(name: str, prompt: str, ref_path: Path, out_path: Path, aspect_ratio: str = "3:4") -> dict:
    last_err = None
    for model in MODELS_TO_TRY:
        for img_size in SIZES_TO_TRY:
            try:
                print(f"[{name}] Trying model={model}, size={img_size}, ar={aspect_ratio}...", flush=True)
                res = gv.generate_keyframe_image(
                    prompt=prompt,
                    output_path=out_path,
                    model=model,
                    reference_images=[str(ref_path)],
                    aspect_ratio=aspect_ratio,
                    image_size=img_size,
                    timeout_sec=240,
                    dry_run=False,
                )
                print(f"[{name}] SUCCESS with model={model}, size={img_size} -> {out_path} ({res.get('size_bytes')} bytes)", flush=True)
                return res
            except Exception as exc:
                err_msg = str(exc)
                print(f"[{name}] Failed ({model}, size={img_size}): {err_msg}", flush=True)
                last_err = exc
                # If 503 / capacity / model unavailable, skip remaining sizes for this model
                if "503" in err_msg or "UNAVAILABLE" in err_msg or "capacity" in err_msg.lower() or "not found" in err_msg.lower():
                    break
    raise RuntimeError(f"All models failed for {name}: {last_err}")


def main() -> int:
    tasks = [
        {
            "name": "airin",
            "ref": DRAFT_DIR / "ref_airin.png",
            "out": DRAFT_DIR / "gen_airin_kimono.png",
            "ar": "3:4",
            "prompt": (
                "Edit this exact chibi 3D figure character ('Airin') into a festive Japanese New Year kimono outfit while strictly preserving her exact face, proportions, and 3D figure render style.\n"
                "MUST PRESERVE EXACTLY:\n"
                "- Exact chibi 3D figure / matte soft resin-clay doll render aesthetic (~2.3-head-tall chibi proportions, bright high-key soft studio lighting, pale matte porcelain-white doll skin, subtle soft contour shading).\n"
                "- Exact face identity: pastel pink hair with M-shaped center bangs, big round eyes (soft grey-brown upper iris, pale icy-blue lower iris, brown eyelashes), tiny dot nose, cute cat-like 'ω' mouth, the SMALL PINK HEART MARK on her left cheek (viewer's right cheek below her eye), and the small white angel-wing ear accessories on both sides.\n"
                "- Front-facing standing pose with her right hand raised holding a prop and left arm slightly out.\n"
                "NEW YEAR CHANGES:\n"
                "- Outfit: Replace the western idol dress with a gorgeous, cute Japanese New Year FURISODE KIMONO in pastel pink, crisp white, and gold, featuring delicate sakura and plum blossom patterns, a cute festive pink-and-gold brocade obi sash with a heart-shaped obidome accent in the center, white tabi socks, and cute pink-and-gold traditional zori/pokkuri sandals.\n"
                "- Hairstyle: Keep her pastel pink hair and twin-tail silhouette, arranged into a festive Japanese New Year twin-tail braided bun updo with soft twin curls, decorated with traditional pink-and-white tsumami-zaiku plum/camellia flower kanzashi ornaments, golden accents, and red-white-gold mizuhiki ribbons (replacing the western tiara).\n"
                "- Held prop: In her raised right hand, replace the wand with a cute pastel-pink, white, and gold festive New Year decorative hagoita paddle adorned with plum blossoms and mizuhiki, matching the 3D figure aesthetic.\n"
                "FRAMING & BACKGROUND:\n"
                "- Full body completely visible from the top of her hair ornaments down to the bottom of her sandals with generous pure solid white (#FFFFFF) margin on all four sides (NO cropping of head, sleeves, prop, or feet).\n"
                "- Pure solid #FFFFFF white background, no background objects, no text, no watermark, no dark floor shadow."
            ),
        },
        {
            "name": "kumagai",
            "ref": DRAFT_DIR / "ref_kumagai.png",
            "out": DRAFT_DIR / "gen_kumagai_kimono.png",
            "ar": "3:4",
            "prompt": (
                "Edit this exact chibi 3D figure character ('Kumagai Airi') into an elegant Japanese New Year kimono outfit while strictly preserving her exact face, welcoming hand pose, proportions, and 3D figure render style.\n"
                "MUST PRESERVE EXACTLY:\n"
                "- Exact chibi 3D figure / matte soft resin-clay doll render aesthetic (~2.5-head-tall chibi proportions, bright high-key soft studio lighting, pale matte porcelain-white doll skin, subtle soft shading).\n"
                "- Exact face identity: glossy ash-brown / medium-dark brown hair with her exact side-parted sweeping bangs (parted on viewer's left, sweeping right) and face-framing side strands, big warm amber-brown eyes, gentle eyebrows, and warm open-mouthed cheerful smile.\n"
                "- Exact pose: HER RIGHT ARM (viewer's left) extended outward to the side with open palm facing upward in a polite welcoming/presenting gesture, her left hand resting neatly in front of her waist/obi, standing neatly facing forward.\n"
                "NEW YEAR CHANGES:\n"
                "- Outfit: Replace the navy top and white skirt with an elegant, festive Japanese New Year FURISODE KIMONO in clear light blue, deep navy blue, crisp white, and festive crimson-red & gold accents, patterned with refined traditional Japanese camellia and plum blossoms and gold motifs, a luxurious gold-and-crimson brocade obi sash with decorative obijime cord, white tabi socks, and elegant traditional zori sandals.\n"
                "- Hairstyle: Keep her long ash-brown hair and sweeping bangs intact, styled into an elegant Japanese half-up hairstyle (wa-sou half-up) adorned with tasteful light-blue, crimson-red, white, and gold tsumami-zaiku flower hair ornaments and a small decorative tassel.\n"
                "FRAMING & BACKGROUND:\n"
                "- Full body completely visible from the top of her head down to the bottom of her sandals, including her extended right hand and long furisode sleeves, with generous pure solid white (#FFFFFF) margin on all four sides (NO cropping of fingers, sleeves, head, or feet).\n"
                "- Pure solid #FFFFFF white background, no background objects, no text, no watermark, no dark floor shadow."
            ),
        },
        {
            "name": "kadomatsu",
            "ref": DRAFT_DIR / "ref_full.png",
            "out": DRAFT_DIR / "gen_kadomatsu.png",
            "ar": "3:4",
            "prompt": (
                "Using the exact 3D chibi figure / matte soft resin-clay miniature render aesthetic and bright high-key soft studio lighting shown in the reference image, generate ONLY a single festive Japanese New Year KADOMATSU (門松) 3D CG prop (NO characters in the image!).\n"
                "STYLE & DESIGN:\n"
                "- Must look like a matching 3D miniature prop from the exact same figure set: soft matte resin/clay 3D CG surface, gently rounded edges, bright high-key studio lighting, clean soft shading, harmonious bright festive colors (NOT dark photorealistic bamboo and NOT flat 2D illustration).\n"
                "- Single festive Kadomatsu viewed straight-on from the front: three diagonally cut smooth green bamboo stalks in the center, lush rounded green pine branches, cute red and white plum blossoms (ume), decorative red-and-white ornamental cabbage/leaves, a small golden folding fan accent, festive red-white-gold mizuhiki knot, and a neat woven straw base wrapped with bright red-and-white decorative rope and tassels.\n"
                "FRAMING & BACKGROUND:\n"
                "- Single complete Kadomatsu centered in the frame from the top bamboo tip down to the bottom of the base with generous pure solid white (#FFFFFF) margin on all four sides (NO cropping).\n"
                "- Pure solid #FFFFFF white background, NO characters, NO text, NO watermark, NO dark floor shadow."
            ),
        },
    ]

    results = {}
    for t in tasks:
        results[t["name"]] = generate_with_fallback(
            name=t["name"],
            prompt=t["prompt"],
            ref_path=t["ref"],
            out_path=t["out"],
            aspect_ratio=t["ar"],
        )

    summary_path = DRAFT_DIR / "generation_manifest.json"
    summary_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL DONE:", summary_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
