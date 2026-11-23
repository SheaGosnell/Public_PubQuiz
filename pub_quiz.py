import numpy as np
from PIL import Image

_orig_fromarray = Image.fromarray
def _patched_fromarray(obj, mode=None):
    if mode == "RGBA" and isinstance(obj, np.ndarray) and obj.ndim == 2:
        obj = np.zeros((*obj.shape, 4), dtype=np.uint8)
    return _orig_fromarray(obj, mode=mode)
Image.fromarray = _patched_fromarray

import json
import subprocess
import textwrap
from pathlib import Path
from manim import *
from manim_slides import Slide

QUESTIONS_FILE = "questions.json"

# ==========================================
# 1. BRANDING & THEME CONFIGURATION
# ==========================================
THEME = {
    "bg_color": "#121629",               # Fallback color if bg_image isn't found
    "bg_image": "assets/background.jpg", # Full-screen background image (optional)
    "bg_opacity": 0.35,                  # Dim background so white text stays readable
    "logo_left": "assets/pub_logo.png",  # Top-left corner logo (optional)
    "logo_right": "assets/sponsor_logo.png", # Top-right corner logo (optional)
    "logo_height": 0.75,                 # Height in Manim units (screen is 8 units tall)
    "logo_margin": 0.35,                 # Distance from screen edges
    "accent_color": "#eebbc3",
    "text_color": "#fffffe",
    "muted_color": "#b8c1ec",
}


def load_quiz_data(filepath=QUESTIONS_FILE):
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Could not find {filepath}. Make sure it is in the same directory.")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def make_wrapped_paragraph(
    text,
    wrap_width=52,
    max_screen_width=12.2,
    font_size=38,
    color=THEME["text_color"],
    weight=NORMAL,
    line_spacing=1.25,
):
    """Wraps long strings cleanly across lines and scales down if still too wide."""
    wrapped_lines = []
    for paragraph in str(text).splitlines():
        lines = textwrap.wrap(paragraph, width=wrap_width)
        wrapped_lines.extend(lines if lines else [""])

    mob = Paragraph(
        *wrapped_lines,
        font_size=font_size,
        color=color,
        weight=weight,
        alignment="center",
        line_spacing=line_spacing,
    )

    if mob.width > max_screen_width:
        mob.scale_to_fit_width(max_screen_width)

    return mob


class PubQuiz(Slide):
    def setup_branding(self):
        """Creates persistent background image and corner logos across all slides."""
        self.camera.background_color = ManimColor(THEME["bg_color"])
        branding_elements = []

        # 1. Custom Background Image
        bg_path = Path(THEME["bg_image"])
        if THEME["bg_image"] and bg_path.exists():
            bg = ImageMobject(str(bg_path))
            scale_x = config.frame_width / bg.width
            scale_y = config.frame_height / bg.height
            bg.scale(max(scale_x, scale_y))
            bg.move_to(ORIGIN)
            bg.set_opacity(THEME["bg_opacity"])
            bg.set_z_index(-10)
            branding_elements.append(bg)

        # 2. Top-Left Logo
        left_path = Path(THEME["logo_left"])
        if THEME["logo_left"] and left_path.exists():
            logo_l = ImageMobject(str(left_path))
            logo_l.scale_to_fit_height(THEME["logo_height"])
            logo_l.to_corner(UL, buff=THEME["logo_margin"])
            logo_l.set_z_index(10)
            branding_elements.append(logo_l)

        # 3. Top-Right Logo
        right_path = Path(THEME["logo_right"])
        if THEME["logo_right"] and right_path.exists():
            logo_r = ImageMobject(str(right_path))
            logo_r.scale_to_fit_height(THEME["logo_height"])
            logo_r.to_corner(UR, buff=THEME["logo_margin"])
            logo_r.set_z_index(10)
            branding_elements.append(logo_r)

        return branding_elements

    def construct(self):
        branding = self.setup_branding()
        quiz_rounds = load_quiz_data()

        # Title Slide (fade branding in alongside the title so Cairo handles the ImageMobjects cleanly)
        title = Text("PUB QUIZ NIGHT", font_size=72, color=THEME["accent_color"], weight=BOLD)
        subtitle = Text("Grab a pen and team sheet!", font_size=32, color=THEME["muted_color"])
        subtitle.next_to(title, DOWN, buff=0.5)

        intro_anims = [FadeIn(title, shift=UP), FadeIn(subtitle)]
        intro_anims.extend(FadeIn(item) for item in branding)

        self.play(*intro_anims)
        self.next_slide()
        self.play(FadeOut(title), FadeOut(subtitle))

        # Loop through each round from JSON
        for round_data in quiz_rounds:
            self.run_round(round_data)

    def run_round(self, round_data):
        r_title = make_wrapped_paragraph(
            round_data["round_title"],
            wrap_width=34,
            font_size=54,
            color=THEME["accent_color"],
            weight=BOLD,
        )
        self.play(Write(r_title))
        self.next_slide()
        self.play(FadeOut(r_title))

        questions = round_data["questions"]

        # --- PHASE A: ASK ALL QUESTIONS IN THE ROUND ---
        for item in questions:
            self.show_question_slide(item)

        # --- INTERMISSION SLIDE ---
        intermission = make_wrapped_paragraph(
            f"End of {round_data['round_title']}!\nReady for the answers?",
            wrap_width=40,
            font_size=44,
            color=THEME["text_color"],
            weight=BOLD,
            line_spacing=1.3,
        )
        self.play(FadeIn(intermission))
        self.next_slide()
        self.play(FadeOut(intermission))

        # --- PHASE B: REVEAL ALL ANSWERS FOR THE ROUND ---
        for item in questions:
            self.show_answer_slide(item)

    def show_question_slide(self, item):
        q_type = item.get("type", "text")
        media_path = item.get("media", "")

        # Extra top buffer (1.35) leaves clean breathing room for top corner logos
        if q_type == "text":
            q_text = make_wrapped_paragraph(
                item["q"],
                wrap_width=46,
                font_size=42,
                color=THEME["text_color"],
            )
            q_text.move_to(ORIGIN)
        else:
            q_text = make_wrapped_paragraph(
                item["q"],
                wrap_width=50,
                max_screen_width=10.5,  # Narrower width so top lines never touch corner logos
                font_size=36,
                color=THEME["text_color"],
            )
            q_text.to_edge(UP, buff=1.15)

        elements = [q_text]

        # Image Questions
        if q_type == "image" and media_path and Path(media_path).exists():
            img = ImageMobject(media_path)
            available_height = max(2.4, 5.8 - q_text.height)
            img.scale_to_fit_height(available_height)
            if img.width > 11.5:
                img.scale_to_fit_width(11.5)
            img.next_to(q_text, DOWN, buff=0.45)
            elements.append(img)

        # Audio / Video Placeholder
        elif q_type in ("audio", "video"):
            badge = Text(
                f"▶ Play {q_type.upper()} clip below",
                font_size=26,
                color=THEME["accent_color"],
            )
            badge.next_to(q_text, DOWN, buff=0.6)
            elements.append(badge)

        self.play(FadeIn(q_text))
        if len(elements) > 1:
            self.play(*[FadeIn(el) for el in elements[1:]])

        self.next_slide()
        self.play(*[FadeOut(el) for el in elements])

    def show_answer_slide(self, item):
        q_small = make_wrapped_paragraph(
            item["q"],
            wrap_width=56,
            max_screen_width=10.5,
            font_size=28,
            color=THEME["muted_color"],
        )
        q_small.to_edge(UP, buff=1.15)

        ans_text = make_wrapped_paragraph(
            f"Answer: {item['a']}",
            wrap_width=42,
            max_screen_width=10.5,
            font_size=40,
            color=THEME["accent_color"],
            weight=BOLD,
        )

        box_height = max(2.0, ans_text.height + 0.9)
        ans_box = RoundedRectangle(
            corner_radius=0.2,
            width=11.2,
            height=box_height,
            color=THEME["accent_color"],
            fill_color=THEME["bg_color"],
            fill_opacity=0.75,  # Slightly darker fill so answers pop over background images
        )
        ans_text.move_to(ans_box.get_center())

        ans_group = VGroup(ans_box, ans_text).next_to(q_small, DOWN, buff=0.8)

        self.play(FadeIn(q_small))
        self.play(GrowFromCenter(ans_group))
        self.next_slide()
        self.play(FadeOut(q_small), FadeOut(ans_group))


def get_media_slide_map(quiz_rounds):
    """Maps exact 0-based slide indices to their audio/video items."""
    slide_idx = 1  # Slide 0 is the main Title Slide
    media_map = {}

    for round_data in quiz_rounds:
        slide_idx += 1  # Round Intro slide
        questions = round_data["questions"]

        for item in questions:
            if item.get("type") in ("audio", "video") and item.get("media"):
                media_map[slide_idx] = item
            slide_idx += 1

        slide_idx += 1  # Round Intermission slide
        slide_idx += len(questions)  # Answer slides

    return media_map


def build_html_with_media(html_file="pub_quiz.html"):
    quiz_rounds = load_quiz_data()

    # 1. Render Manim Slides
    subprocess.run(["manim-slides", "render", __file__, "PubQuiz"], check=True)

    # 2. Convert to Reveal.js HTML
    subprocess.run(["manim-slides", "convert", "PubQuiz", html_file], check=True)

    # 3. Inject HTML5 audio/video elements onto exact slide indices
    html_path = Path(html_file)
    content = html_path.read_text(encoding="utf-8")
    media_map = get_media_slide_map(quiz_rounds)

    sections = content.split("<section")
    for slide_idx, item in media_map.items():
        section_pos = slide_idx + 1  # Account for split offset
        if section_pos < len(sections):
            if item["type"] == "audio":
                player = (
                    f'<audio controls style="position:absolute; bottom:80px; left:50%; '
                    f'transform:translateX(-50%); z-index:99; width:450px;">'
                    f'<source src="{item["media"]}" type="audio/mpeg"></audio>'
                )
            else:
                player = (
                    f'<video controls width="640" style="position:absolute; bottom:50px; left:50%; '
                    f'transform:translateX(-50%); z-index:99; border-radius:12px;">'
                    f'<source src="{item["media"]}" type="video/mp4"></video>'
                )
            sections[section_pos] = sections[section_pos].replace("</section>", f"{player}</section>", 1)

    html_path.write_text("<section".join(sections), encoding="utf-8")
    print(f"Build complete! Open {html_file} in your browser.")


if __name__ == "__main__":
    build_html_with_media()

