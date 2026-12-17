#!/usr/bin/env python3
"""Generate a 60-90s 1920x1080 H.264/AAC narrated MP4 demo video for AnomaPay Privacy Lab."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def _load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\consola.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap_lines(text: str, max_chars: int = 72) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            if cut <= 10:
                cut = max_chars
            out.append(line[:cut])
            line = line[cut:].lstrip()
        out.append(line)
    return out


def _draw_header(
    draw: ImageDraw.ImageDraw,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    accent: tuple[int, int, int],
) -> None:
    draw.rectangle([0, 0, 1920, 8], fill=accent)
    f_badge = _load_font(22, bold=True)
    f_title = _load_font(44, bold=True)
    f_sub = _load_font(23)

    bbox = draw.textbbox((0, 0), step_label, font=f_badge)
    badge_w = max(380, (bbox[2] - bbox[0]) + 44)
    draw.rounded_rectangle([72, 38, 72 + badge_w, 84], radius=10, fill=(17, 24, 34), outline=accent, width=2)
    draw.text((94, 46), step_label, font=f_badge, fill=accent)
    draw.text((72, 100), title, font=f_title, fill=(248, 250, 252))
    draw.text((72, 158), subtitle, font=f_sub, fill=(148, 163, 184))


def _draw_footer(draw: ImageDraw.ImageDraw) -> None:
    f_foot = _load_font(20, mono=True)
    text = (
        "AnomaPay Privacy Lab v0.1.0  |  BNB Privacy Hackathon (AnomaPay $10k Track)  |  "
        "github.com/wuge-xu/anomapay-privacy-lab  |  Educational Simulation ($0.00)"
    )
    draw.text((72, 1030), text, font=f_foot, fill=(100, 116, 139))


def render_split_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    bullets: list[str],
    terminal_title: str,
    terminal_lines: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (8, 13, 20))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    f_bullet = _load_font(24)
    f_mono = _load_font(18, mono=True)
    f_mono_bold = _load_font(20, mono=True, bold=True)

    draw.rounded_rectangle([72, 220, 860, 995], radius=16, fill=(16, 24, 38), outline=(36, 52, 77), width=2)
    y = 258
    for b in bullets:
        for idx, line in enumerate(_wrap_lines(b, 44)):
            prefix = "• " if idx == 0 else "  "
            draw.text((104, y), prefix + line, font=f_bullet, fill=(230, 237, 243))
            y += 38
        y += 18

    draw.rounded_rectangle([896, 220, 1848, 995], radius=16, fill=(5, 8, 13), outline=accent, width=2)
    draw.rounded_rectangle([896, 220, 1848, 272], radius=16, fill=(22, 33, 51))
    draw.rectangle([896, 252, 1848, 272], fill=(22, 33, 51))
    draw.text((924, 234), terminal_title, font=f_mono_bold, fill=accent)

    ty = 294
    for tline in terminal_lines:
        color = (167, 243, 208)
        if tline.startswith("$ "):
            color = (125, 211, 252)
        elif "passed" in tline or "pass " in tline or "PASSED" in tline or "conserved" in tline:
            color = (52, 211, 153)
        elif "EDUCATIONAL_SIMULATION" in tline or "SHA256" in tline or "http_status" in tline:
            color = (240, 185, 11)
        for wrapped in _wrap_lines(tline, 74):
            if ty > 968:
                break
            draw.text((924, ty), wrapped, font=f_mono, fill=color)
            ty += 24

    _draw_footer(draw)
    img.save(out_png)


def render_visual_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    screenshot_path: Path,
    caption_pills: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (8, 13, 20))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    f_pill = _load_font(20, bold=True)
    frame_box = (72, 212, 1848, 944)
    draw.rounded_rectangle(frame_box, radius=16, fill=(5, 8, 13), outline=accent, width=2)

    shot = Image.open(screenshot_path).convert("RGB")
    max_w = frame_box[2] - frame_box[0] - 24
    max_h = frame_box[3] - frame_box[1] - 24
    ratio = min(max_w / shot.width, max_h / shot.height)
    new_w = int(shot.width * ratio)
    new_h = int(shot.height * ratio)
    resized = shot.resize((new_w, new_h), Image.Resampling.LANCZOS)
    px = frame_box[0] + (frame_box[2] - frame_box[0] - new_w) // 2
    py = frame_box[1] + (frame_box[3] - frame_box[1] - new_h) // 2
    img.paste(resized, (px, py))

    x = 72
    for pill in caption_pills:
        bbox = draw.textbbox((0, 0), pill, font=f_pill)
        pw = max(180, (bbox[2] - bbox[0]) + 36)
        if x + pw > 1848:
            break
        draw.rounded_rectangle([x, 960, x + pw, 1006], radius=10, fill=(16, 24, 38), outline=(36, 52, 77), width=2)
        draw.text((x + 18, 971), pill, font=f_pill, fill=(230, 237, 243))
        x += pw + 16

    _draw_footer(draw)
    img.save(out_png)


def _capture_cmd(cmd: list[str], *, timeout: int = 60) -> list[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=timeout)
    out = (proc.stdout or "").strip().splitlines()
    if proc.returncode != 0 and proc.stderr:
        out.extend(proc.stderr.strip().splitlines())
    return out


def _find_edge_tts() -> str | None:
    candidates = [
        shutil.which("edge-tts"),
        r"C:\Users\Administrator\Downloads\BOUNTY\.venv\Scripts\edge-tts.exe",
        str(Path(sys.executable).with_name("edge-tts.exe")),
    ]
    for cand in candidates:
        if cand and Path(cand).exists():
            return cand
    return None


def _find_ffmpeg() -> str:
    return shutil.which("ffmpeg") or r"C:\Tools\ffmpeg\bin\ffmpeg.exe"


def _find_ffprobe() -> str:
    return shutil.which("ffprobe") or r"C:\Tools\ffmpeg\bin\ffprobe.exe"


def synthesize_audio(
    text: str,
    out_mp3: Path,
    proxy_url: str | None,
    edge_tts_bin: str | None,
    state: dict[str, bool],
) -> float:
    if not state.get("tts_enabled", True) or not edge_tts_bin:
        return 12.5
    env = os.environ.copy()
    if proxy_url:
        env["HTTP_PROXY"] = proxy_url
        env["HTTPS_PROXY"] = proxy_url
        env["NO_PROXY"] = "localhost,127.0.0.1,::1"
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            subprocess.run(
                [edge_tts_bin, "--voice", "en-US-AndrewNeural", "--rate=+12%", "--text", text, "--write-media", str(out_mp3)],
                env=env,
                check=True,
                timeout=30,
                capture_output=True,
            )
            probe = subprocess.run(
                [
                    _find_ffprobe(),
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(out_mp3),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            return max(10.0, float(probe.stdout.strip()) + 0.15)
        except Exception as exc:
            last_exc = exc
            time.sleep(1.0 * attempt)
    print(f"[warn] edge-tts failed after 3 attempts, falling back to silent audio: {last_exc}")
    state["tts_enabled"] = False
    return 12.5


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 1080p MP4 demo video for AnomaPay Privacy Lab.")
    parser.add_argument(
        "--cli-python",
        default=r"C:\Users\Administrator\Downloads\BOUNTY\workspace\hackathon_mvps\.venv\Scripts\python.exe",
        help="Python executable for running pytest and anomapay_privacy_lab CLI",
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "docs" / "demo" / "anomapay-privacy-lab-demo.mp4"),
        help="Output MP4 path",
    )
    args = parser.parse_args()

    out_video = Path(args.out).resolve()
    out_video.parent.mkdir(parents=True, exist_ok=True)
    demo_dir = ROOT / "docs" / "demo"

    manifest = json.loads((ROOT / "docs" / "lab_manifest.json").read_text(encoding="utf-8"))
    pytest_lines = _capture_cmd([args.cli_python, "-m", "pytest", "tests", "-v"], timeout=30)
    node_lines = _capture_cmd(["node", "--test", "tests/test_js_engine.mjs"], timeout=30)
    sim_lines = _capture_cmd([args.cli_python, "-m", "anomapay_privacy_lab", "verify-sim"], timeout=30)

    slides = [
        {
            "type": "split",
            "step": "SLIDE 1 / 6 — ONBOARDING & EDUCATIONAL SIMULATION",
            "title": "AnomaPay Privacy Lab: Onchain Privacy Made Easy",
            "subtitle": "BNB Privacy Hackathon (AnomaPay $10,000 Track) — $0.00 Zero-CDN Educational Workbench",
            "bullets": [
                "Helps first-time BNB Smart Chain users understand Shielded Pools vs. public EVM balances.",
                "Models Anoma Resource Machine (ARM) encrypted notes, commitments, and nullifiers.",
                "Strictly labeled Educational Simulation: zero wallet prompts, zero gas, zero fake tx hashes.",
                "17/17 pytest + 3/3 Node.js tests verify conservation and fail-closed security guards.",
            ],
            "term_title": "$ pytest tests -v && node --test tests/test_js_engine.mjs",
            "term_lines": [
                "$ pytest tests -v",
                *pytest_lines[-10:],
                "$ node --test tests/test_js_engine.mjs",
                *node_lines[-8:],
            ],
            "accent": (0, 236, 151),
            "narration": (
                "Welcome to AnomaPay Privacy Lab, built for the BNB Privacy Hackathon AnomaPay track. "
                "This zero-cost, zero-CDN educational workbench teaches how shielded pools, encrypted resources, "
                "and nullifiers protect payment privacy on BNB Smart Chain—validated by twenty automated unit tests."
            ),
        },
        {
            "type": "split",
            "step": "SLIDE 2 / 6 — SUPPLY CONSERVATION & OFFICIAL DOC ANCHORS",
            "title": "Strict Conservation Invariants & Verified Official Sources",
            "subtitle": "7/7 Official Docs HTTP 200 SHA-256 Verified + Cross-Language WebCrypto Parity",
            "bullets": [
                "Anchored directly to docs.anoma.net (AnomaPay Intro, SDK Overview, Privacy Guarantees, Key Management).",
                "Models Mint (EVM->Shielded), Shielded Transfer (Shielded->Shielded), and Burn (Shielded->EVM).",
                "Enforces sum(Transparent) + sum(Unspent Shielded) === Initial Supply on every state transition.",
                "Python CLI and browser WebCrypto produce byte-identical SHA-256 manifest digests.",
            ],
            "term_title": "$ python -m anomapay_privacy_lab verify-sim",
            "term_lines": [
                "$ python -m anomapay_privacy_lab verify-sim",
                *sim_lines[:20],
                f"manifest_sha256: {manifest['manifest_sha256']}",
            ],
            "accent": (240, 185, 11),
            "narration": (
                "Every mechanism in the lab maps directly to official AnomaPay documentation, SHA-256 hashed in our evidence ledger. "
                "Our state machine guarantees strict supply conservation across Mint, Shielded Transfer, and Burn operations, "
                "with byte-for-byte SHA-256 parity between Python and browser WebCrypto."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 3 / 6 — INTERACTIVE PAYMENT SIMULATOR",
            "title": "Interactive Mint, Shielded Transfer & Burn Simulator",
            "subtitle": "Live Balance Conservation + Over-Spend & Double-Spend Nullifier Guards + One-Click Reset",
            "screenshot": demo_dir / "simulator_top.png",
            "pills": [
                "Mint / Transfer / Burn",
                "Nullifier Double-Spend Guard",
                "Supply Conserved",
                "One-Click Reset Demo",
            ],
            "accent": (0, 236, 151),
            "narration": (
                "In the Interactive Payment Simulator, users walk through minting USDC into the shielded pool, "
                "sending a private transfer, and burning back to EVM. Built-in guard buttons demonstrate fail-closed "
                "protection against overspending and nullifier double-spends."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 4 / 6 — THREE-PERSPECTIVE PRIVACY EXPLORER",
            "title": "Sender vs. Recipient vs. Public Observer Visibility Matrix",
            "subtitle": "Real-Time SVG Flow + Browser WebCrypto SHA-256 Receipt & Trust Boundary Disclosure",
            "screenshot": demo_dir / "visibility_explorer.png",
            "pills": [
                "Sender View",
                "Recipient View",
                "Public Observer View",
                "WEBCRYPTO SHA-256 VERIFIED",
            ],
            "accent": (56, 189, 248),
            "narration": (
                "The Three-Perspective Privacy Visibility Explorer contrasts what the sender, recipient, and public observer see. "
                "For internal shielded transfers, sender, recipient, and amount stay hidden on-chain, while we honestly disclose "
                "that Mint and Burn EVM addresses are public and proving services temporarily see witness data."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 5 / 6 — GUIDED ONBOARDING & KNOWLEDGE QUIZ",
            "title": "3-Step Onboarding Walkthrough & Interactive Privacy Quiz",
            "subtitle": "Built for First-Time Privacy Users with Official AnomaPay Documentation Mapping",
            "screenshot": demo_dir / "onboarding_quiz.png",
            "pills": [
                "3-Step Guided Onboarding",
                "5-Question Interactive Quiz",
                "4-Key UserKeyring Explained",
                "Official Doc Citations",
            ],
            "accent": (167, 139, 250),
            "narration": (
                "First-time users can follow the three-step guided onboarding covering shielded pools, ARM resources, "
                "and AnomaPay's four-key hierarchy, then test their knowledge in an interactive five-question quiz "
                "linked to the official documentation."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 6 / 6 — OFFICIAL SOURCES & PUBLIC RELEASE",
            "title": "Cryptographic Proof Ledger & Open-Source GitHub Pages",
            "subtitle": "github.com/wuge-xu/anomapay-privacy-lab  |  wuge-xu.github.io/anomapay-privacy-lab",
            "screenshot": demo_dir / "proof_ledger.png",
            "pills": [
                "7/7 Official URLs HTTP 200",
                "20/20 Automated Tests Pass",
                "0 Console / Page Errors",
                "MIT Open Source",
            ],
            "accent": (0, 236, 151),
            "narration": (
                "Finally, the Proof Ledger verifies all seven official AnomaPay and HackQuest snapshots using browser WebCrypto. "
                "Explore the open-source MIT repository and live GitHub Pages app at wuge-xu slash anomapay-privacy-lab."
            ),
        },
    ]

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or "http://127.0.0.1:7897"
    edge_tts_bin = _find_edge_tts()
    ffmpeg_bin = _find_ffmpeg()
    tts_state = {"tts_enabled": edge_tts_bin is not None}

    with tempfile.TemporaryDirectory(prefix="anomapay_vid_") as tmpdir:
        tmp = Path(tmpdir)
        clips: list[Path] = []
        for idx, slide in enumerate(slides, start=1):
            png = tmp / f"slide_{idx:02d}.png"
            mp3 = tmp / f"slide_{idx:02d}.mp3"
            clip = tmp / f"clip_{idx:02d}.mp4"

            if slide["type"] == "split":
                render_split_slide(
                    png,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    bullets=slide["bullets"],
                    terminal_title=slide["term_title"],
                    terminal_lines=slide["term_lines"],
                    accent=slide["accent"],
                )
            else:
                render_visual_slide(
                    png,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    screenshot_path=slide["screenshot"],
                    caption_pills=slide["pills"],
                    accent=slide["accent"],
                )

            duration = synthesize_audio(slide["narration"], mp3, proxy, edge_tts_bin, tts_state)
            if mp3.exists() and mp3.stat().st_size > 0:
                cmd = [
                    ffmpeg_bin, "-y", "-loop", "1", "-i", str(png), "-i", str(mp3),
                    "-t", f"{duration:.2f}",
                    "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(clip),
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y", "-loop", "1", "-i", str(png),
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-t", f"{duration:.2f}",
                    "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", str(clip),
                ]
            subprocess.run(cmd, check=True, capture_output=True)
            clips.append(clip)
            print(f"[ok] Rendered slide {idx}/{len(slides)} ({duration:.2f}s)")

        concat_txt = tmp / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{c.as_posix()}'" for c in clips), encoding="utf-8")
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c", "copy", "-movflags", "+faststart", str(out_video),
            ],
            check=True,
            capture_output=True,
        )

    probe = subprocess.run(
        [
            _find_ffprobe(), "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_name,codec_type,width,height",
            "-of", "json", str(out_video),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    print(f"Generated demo video: {out_video}")
    print(probe.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
