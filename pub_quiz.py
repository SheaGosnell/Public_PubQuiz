import json
import subprocess
import textwrap
from pathlib import Path
from manim import *
from manim_slides import Slide

QUESTIONS_FILE = "questions.json"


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
    color="#fffffe",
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
    def construct(self):
        self.camera.background_color = ManimColor("#121629")
        quiz_rounds = load_quiz_data()

        # Title Slide
        title = Text("PUB QUIZ NIGHT", font_size=72, color="#eebbc3", weight=BOLD)
        subtitle = Text("Grab a pen and team sheet!", font_size=32, color="#b8c1ec")
        subtitle.next_to(title, DOWN, buff=0.5)

        self.play(FadeIn(title, shift=UP), FadeIn(subtitle))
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
            color="#eebbc3",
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
            color="#fffffe",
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

        # Center text-only questions vertically; push media questions to the top
        if q_type == "text":
            q_text = make_wrapped_paragraph(
                item["q"],
                wrap_width=46,
                font_size=42,
                color="#fffffe",
            )
            q_text.move_to(ORIGIN)
        else:
            q_text = make_wrapped_paragraph(
                item["q"],
                wrap_width=54,
                font_size=36,
                color="#fffffe",
            )
            q_text.to_edge(UP, buff=0.8)

        elements = [q_text]

        # Image Questions (dynamically sized to fit below wrapped question text)
        if q_type == "image" and media_path and Path(media_path).exists():
            img = ImageMobject(media_path)
            available_height = max(2.5, 6.2 - q_text.height)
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
                color="#eebbc3",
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
            wrap_width=64,
            font_size=28,
            color="#b8c1ec",
        )
        q_small.to_edge(UP, buff=0.9)

        ans_text = make_wrapped_paragraph(
            f"Answer: {item['a']}",
            wrap_width=42,
            max_screen_width=10.5,
            font_size=40,
            color="#eebbc3",
            weight=BOLD,
        )

        # Resize the answer box dynamically to fit multi-line answers
        box_height = max(2.0, ans_text.height + 0.9)
        ans_box = RoundedRectangle(
            corner_radius=0.2,
            width=11.2,
            height=box_height,
            color="#eebbc3",
            fill_opacity=0.15,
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

