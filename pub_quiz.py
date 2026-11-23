import re
import subprocess
from pathlib import Path
from manim import *
from manim_slides import Slide

# ==========================================
# 1. QUIZ DATA (Define your rounds here)
# ==========================================
QUIZ_ROUNDS = [
    {
        "round_title": "Round 1: General Knowledge & Media",
        "questions": [
            {
                "q": "1. What is the capital city of New Zealand?",
                "a": "Wellington",
                "type": "text",
            },
            {
                "q": "2. Name the landmark shown in this photo:",
                "a": "Hobbiton (Matamata)",
                "type": "image",
                "media": "assets/hobbiton.jpg",  # Replace with your image path
            },
            {
                "q": "3. Listen to the clip: Name this song and artist.",
                "a": "Royals – Lorde",
                "type": "audio",
                "media": "assets/song_clip.mp3",  # Replace with your audio path
            },
            {
                "q": "4. Watch the clip: What movie is this scene from?",
                "a": "Hunt for the Wilderpeople",
                "type": "video",
                "media": "assets/movie_clip.mp4",  # Replace with your video path
            },
            # Add questions 5 through 10 here...
        ],
    }
]


# ==========================================
# 2. MANIM SLIDES SCENE GENERATOR
# ==========================================
class PubQuiz(Slide):
    def construct(self):
        self.camera.background_color = "#121629"

        # Title Slide
        title = Text("PUB QUIZ NIGHT", font_size=72, color="#eebbc3", weight=BOLD)
        subtitle = Text("Grab a pen and team sheet!", font_size=32, color="#b8c1ec")
        subtitle.next_to(title, DOWN, buff=0.5)

        self.play(FadeIn(title, shift=UP), FadeIn(subtitle))
        self.next_slide()
        self.play(FadeOut(title), FadeOut(subtitle))

        # Loop through each round
        for round_data in QUIZ_ROUNDS:
            self.run_round(round_data)

    def run_round(self, round_data):
        # Round Intro
        r_title = Text(round_data["round_title"], font_size=56, color="#eebbc3", weight=BOLD)
        self.play(Write(r_title))
        self.next_slide()
        self.play(FadeOut(r_title))

        questions = round_data["questions"]

        # Process in batches of 10
        for batch_start in range(0, len(questions), 10):
            batch = questions[batch_start : batch_start + 10]

            # --- PHASE A: ASK 10 QUESTIONS ---
            for item in batch:
                self.show_question_slide(item)

            # --- INTERMISSION SLIDE ---
            intermission = Text(
                "Pens down! Ready for the answers?",
                font_size=48,
                color="#fffffe",
                weight=BOLD,
            )
            self.play(FadeIn(intermission))
            self.next_slide()
            self.play(FadeOut(intermission))

            # --- PHASE B: REVEAL 10 ANSWERS ---
            for item in batch:
                self.show_answer_slide(item)

    def show_question_slide(self, item):
        q_text = Paragraph(
            item["q"],
            font_size=38,
            color="#fffffe",
            alignment="center",
            line_spacing=1.2,
        )
        q_text.to_edge(UP, buff=1.0)

        elements = [q_text]

        # Handle Image Questions
        if item["type"] == "image" and Path(item["media"]).exists():
            img = ImageMobject(item["media"]).scale_to_fit_height(4.2)
            img.next_to(q_text, DOWN, buff=0.5)
            elements.append(img)

        # Placeholder badge for Audio/Video (replaced by HTML5 player on export)
        elif item["type"] in ("audio", "video"):
            badge = Text(
                f"[{item['type'].upper()} CLIP: {item['media']}]",
                font_size=24,
                color="#eebbc3",
            )
            badge.to_edge(DOWN, buff=0.6)
            elements.append(badge)

        self.play(FadeIn(q_text))
        if len(elements) > 1:
            self.play(FadeIn(elements[1]))

        # Pause for the room to answer
        self.next_slide()
        self.play(*[FadeOut(el) for el in elements])

    def show_answer_slide(self, item):
        q_small = Paragraph(
            item["q"],
            font_size=28,
            color="#b8c1ec",
            alignment="center",
        )
        q_small.to_edge(UP, buff=1.2)

        ans_box = RoundedRectangle(
            corner_radius=0.2, width=10, height=2.2, color="#eebbc3", fill_opacity=0.15
        )
        ans_text = Paragraph(
            f"Answer: {item['a']}",
            font_size=42,
            color="#eebbc3",
            weight=BOLD,
            alignment="center",
        )
        ans_group = VGroup(ans_box, ans_text).next_to(q_small, DOWN, buff=1.0)

        self.play(FadeIn(q_small))
        self.play(GrowFromCenter(ans_group))
        self.next_slide()
        self.play(FadeOut(q_small), FadeOut(ans_group))


# ==========================================
# 3. BUILD & INJECT HTML5 AUDIO/VIDEO
# ==========================================
def build_html_with_media(html_file="pub_quiz.html"):
    # Step 1: Render slides via Manim Slides
    subprocess.run(["manim-slides", "render", __file__, "PubQuiz"], check=True)

    # Step 2: Export to Reveal.js HTML
    subprocess.run(["manim-slides", "convert", "PubQuiz", html_file], check=True)

    # Step 3: Inject native <audio> and <video> tags into the exported HTML
    html_path = Path(html_file)
    content = html_path.read_text(encoding="utf-8")

    # Find every media placeholder tag rendered by Manim or match slide sections
    media_items = [
        q for r in QUIZ_ROUNDS for q in r["questions"] if q["type"] in ("audio", "video")
    ]

    # Inject HTML5 player controls into the Reveal.js <section> slides
    sections = content.split("<section")
    media_idx = 0

    for i in range(1, len(sections)):
        if media_idx >= len(media_items):
            break
        # Heuristic: attach media to question slides in order
        # (For exact mapping, match slide index to your question order)
        item = media_items[media_idx]
        if f"[{item['type'].upper()}" in sections[i] or "data-background-video" in sections[i]:
            if item["type"] == "audio":
                player = (
                    f'<audio controls style="position:absolute; bottom:40px; left:50%; '
                    f'transform:translateX(-50%); z-index:99;">'
                    f'<source src="{item["media"]}" type="audio/mpeg"></audio>'
                )
            else:
                player = (
                    f'<video controls width="640" style="position:absolute; bottom:60px; left:50%; '
                    f'transform:translateX(-50%); z-index:99; border-radius:12px;">'
                    f'<source src="{item["media"]}" type="video/mp4"></video>'
                )
            sections[i] = sections[i].replace("</section>", f"{player}</section>", 1)
            media_idx += 1

    html_path.write_text("<section".join(sections), encoding="utf-8")
    print(f"Done! Open {html_file} in your browser.")


if __name__ == "__main__":
    build_html_with_media()

