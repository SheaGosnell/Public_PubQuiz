import json
import subprocess
import textwrap
from pathlib import Path
import numpy as np
from PIL import Image
import html
import re
from team_sheets import generate_team_sheets
from bundle_quiz import bundle_quiz_zip

# Compatibility patch for Manim 0.21.0 + Pillow >= 11.0.0
_orig_fromarray = Image.fromarray
def _patched_fromarray(obj, mode=None):
    if mode == "RGBA" and isinstance(obj, np.ndarray) and obj.ndim == 2:
        obj = np.zeros((*obj.shape, 4), dtype=np.uint8)
    return _orig_fromarray(obj, mode=mode)
Image.fromarray = _patched_fromarray

from manim import *
from manim_slides import Slide
from quiz_media import get_answer_media, get_media_slide_map, get_question_media

QUESTIONS_FILE = "questions.json"
MEDIA_FADE_SECONDS = 1
MEDIA_VBUFF = 0.2

SLIDE_METADATA_FILE = "slide_metadata.json"

# Use "question_media" and optionally "answer_media" for image, audio, or video
# files. Types are inferred from extensions; answers reuse question media by default.

# ==========================================
# 1. BRANDING & THEME CONFIGURATION
# ==========================================
THEME = {
    "bg_color": "#f3f9fc",
    "bg_image": "assets/background.jpg",
    "bg_opacity": 1.0,
    "logo_left": "assets/pub_logo.png",
    "logo_right": "assets/sponsor_logo.png",
    "logo_height": 0.75,
    "logo_margin": 0.35,
    "accent_color": "#8c2d19",
    "answer_color": "#00a82d",
    "text_color": "#1f2421",
    "muted_color": "#5c6760",
}


def load_quiz_data(filepath=QUESTIONS_FILE):
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Could not find {filepath}. Make sure it is in the same directory.")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
        rounds = data.get("rounds", [])

    # Auto-number questions within each round
    for round_data in rounds:
        for idx, question in enumerate(round_data.get("questions", []), start=1):
            question["q"] = f"{idx}. {question['q']}"
    return {
        "title": data.get("title", "PUB QUIZ NIGHT"),
        "subtitle": data.get("subtitle", "Grab a pen and team sheet!"),
        "rounds": data.get("rounds", []),
        "tiebreakers": data.get("tiebreakers",[]),
    }


def make_wrapped_paragraph(
    text,
    wrap_width=52,
    max_screen_width=12.2,
    font_size=38,
    color=THEME["text_color"],
    weight=NORMAL
):
    """Wraps long strings cleanly across lines and scales down if still too wide."""
    wrapped_lines = []
    for paragraph in str(text).splitlines():
        lines = textwrap.wrap(paragraph, width=wrap_width)
        wrapped_lines.extend(lines if lines else [""])

    lines = VGroup(*[
        Text(
            line,
            font_size=font_size,
            color=color,
            weight=weight,
        )
        for line in wrapped_lines
    ])

    lines.arrange(DOWN, center=True, buff=font_size * 0.005)

    for line in lines:
        line.move_to([0, line.get_y(), 0])

    mob = lines

    if mob.width > max_screen_width:
        mob.scale_to_fit_width(max_screen_width)

    return mob


class PubQuiz(Slide):
    skip_reversing = True

    logical_slide_index = 0
    slide_metadata = {}
    def next_slide(self, *args, **kwargs):
        result = super().next_slide(*args, **kwargs)
        self.logical_slide_index += 1
        return result
    def record_media_position(self, previous_element):
        media_top_vh = (
                (config.frame_height / 2 - (previous_element.get_bottom()[1] - MEDIA_VBUFF))
                / config.frame_height
            ) * 100
        self.slide_metadata.setdefault(self.logical_slide_index,{})["media_top_vh"] = round(media_top_vh, 1)

    def setup_branding(self):
        """Creates persistent background image and corner logos across all slides."""
        self.camera.background_color = ManimColor(THEME["bg_color"])
        branding_elements = []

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

        left_path = Path(THEME["logo_left"])
        if THEME["logo_left"] and left_path.exists():
            logo_l = ImageMobject(str(left_path))
            logo_l.scale_to_fit_height(THEME["logo_height"])
            logo_l.to_corner(UL, buff=THEME["logo_margin"])
            logo_l.set_z_index(10)
            branding_elements.append(logo_l)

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
        quiz_data = load_quiz_data()

        # Title Slide (pulled from questions.json)
        title = make_wrapped_paragraph(
            quiz_data["title"],
            wrap_width=24,
            max_screen_width=11.0,
            font_size=72,
            color=THEME["accent_color"],
            weight=BOLD,
        )
        subtitle = make_wrapped_paragraph(
            quiz_data["subtitle"],
            wrap_width=46,
            max_screen_width=11.0,
            font_size=32,
            color=THEME["muted_color"],
        )

        title_group = VGroup(title, subtitle).arrange(DOWN, buff=0.5).move_to(ORIGIN)

        intro_anims = [FadeIn(title, shift=UP), FadeIn(subtitle)]
        intro_anims.extend(FadeIn(item) for item in branding)

        self.play(*intro_anims)
        self.next_slide()
        self.play(FadeOut(title_group))

        # Loop through each round from JSON
        for round_data in quiz_data["rounds"]:
            self.run_round(round_data)
            
        # tally Slide (pulled from questions.json)
        tally = make_wrapped_paragraph(
            'Tallying Points',
            wrap_width=24,
            max_screen_width=11.0,
            font_size=72,
            color=THEME["accent_color"],
            weight=BOLD,
        )
        subtally = make_wrapped_paragraph(
            'Please stand by for results',
            wrap_width=46,
            max_screen_width=11.0,
            font_size=32,
            color=THEME["muted_color"],
        )

        tally_group = VGroup(tally, subtally).arrange(DOWN, buff=0.5).move_to(ORIGIN)

        tally_anims = [FadeIn(tally, shift=UP), FadeIn(subtally)]

        self.play(*tally_anims)
        self.next_slide()
        self.play(FadeOut(tally_group))
        
        # Run additional rounds for each tiebreaker question
        count = 1
        for question in quiz_data["tiebreakers"]:
            round_data = {"round_title":f"Tiebreaker {count}","questions":[question]}
            self.run_round(round_data, skip_intermission=True)
            count = count + 1
        
        # Write Metadata to a file for later use
        Path(SLIDE_METADATA_FILE).write_text(
            json.dumps(self.slide_metadata, indent=2),
            encoding="utf-8",
        )
        
        # Outro Slide (pulled from questions.json)
        outro = make_wrapped_paragraph(
            'That\'s All Folks',
            wrap_width=24,
            max_screen_width=11.0,
            font_size=72,
            color=THEME["accent_color"],
            weight=BOLD,
        )
        suboutro = make_wrapped_paragraph(
            'Thank you for playing',
            wrap_width=46,
            max_screen_width=11.0,
            font_size=32,
            color=THEME["muted_color"],
        )

        outro_group = VGroup(outro, suboutro).arrange(DOWN, buff=0.5).move_to(ORIGIN)

        outro_anims = [FadeIn(outro, shift=UP), FadeIn(suboutro)]

        self.play(*outro_anims)

        print(
            f"Wrote metadata for {len(self.slide_metadata)} slides "
            f"to {SLIDE_METADATA_FILE}"
        )

    def run_round(self, round_data, skip_intermission=False):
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
        if not skip_intermission:
            intermission = make_wrapped_paragraph(
                f"End of {round_data['round_title']}!\nReady for the answers?",
                wrap_width=40,
                font_size=44,
                color=THEME["text_color"],
                weight=BOLD
            )
            self.play(FadeIn(intermission))
            self.next_slide()
            self.play(FadeOut(intermission))

        # --- PHASE B: REVEAL ALL ANSWERS FOR THE ROUND ---
        for item in questions:
            self.show_answer_slide(item)

    def show_question_slide(self, item):
        media_path, q_type = get_question_media(item)

        if q_type is None:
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
                max_screen_width=10.5,
                font_size=36,
                color=THEME["text_color"],
            )
            q_text.to_edge(UP, buff=1.15)

        elements = [q_text]

        if q_type == "image":
            if not Path(media_path).exists():
                raise FileNotFoundError(
                    f"Question image not found for {item['q']!r}: {media_path}"
                )
            img = ImageMobject(media_path)
            available_height = q_text.get_bottom()[1] - ((-config.frame_height / 2) + MEDIA_VBUFF + 0.2)
            img.scale_to_fit_height(available_height)
            if img.width > 11.5:
                img.scale_to_fit_width(11.5)
            img.next_to(q_text, DOWN, buff=MEDIA_VBUFF)
            elements.append(img)

        self.play(FadeIn(q_text))
        if len(elements) > 1:
            self.play(*[FadeIn(el) for el in elements[1:]], run_time=MEDIA_FADE_SECONDS)

        self.record_media_position(q_text)
        self.next_slide()
        self.play(*[FadeOut(el) for el in elements])

    def show_answer_slide(self, item):
        answer_media_path, answer_media_type = get_answer_media(item)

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
            font_size=28,
            color=THEME["answer_color"],
            weight=BOLD,
        )

        box_height = max(1.0, ans_text.height + 0.4)
        ans_box = RoundedRectangle(
            corner_radius=0.2,
            width=11.2,
            height=box_height,
            color=THEME["answer_color"],
            fill_color=THEME["bg_color"],
            fill_opacity=0.85,
        )
        ans_text.move_to(ans_box.get_center())

        ans_group = VGroup(ans_box, ans_text).next_to(q_small, DOWN, buff=0.2)

        answer_image = None
        if answer_media_type == "image":
            image_path = Path(answer_media_path)
            if not image_path.exists():
                raise FileNotFoundError(
                    f"Answer image not found for {item['q']!r}: {answer_media_path}"
                )
            answer_image = ImageMobject(str(image_path))
            available_height = ans_group.get_bottom()[1] - ((-config.frame_height / 2) + MEDIA_VBUFF + 0.2)
            answer_image.scale_to_fit_height(available_height)
            if answer_image.width > 11.5:
                answer_image.scale_to_fit_width(11.5)
            answer_image.next_to(ans_group, DOWN, buff=MEDIA_VBUFF)

        self.play(FadeIn(q_small))
        self.play(GrowFromCenter(ans_group), run_time=MEDIA_FADE_SECONDS)
        if answer_image is not None:
            self.play(FadeIn(answer_image))
        self.record_media_position(ans_group)
        self.next_slide()
        fade_outs = [FadeOut(q_small), FadeOut(ans_group)]
        if answer_image is not None:
            fade_outs.append(FadeOut(answer_image))
        self.play(*fade_outs)


def build_html_with_media(html_file="pub_quiz.html"):
    quiz_data = load_quiz_data()

    # Render Manim Slides
    subprocess.run(["manim-slides", "render", __file__, "PubQuiz"], check=True)
    # Convert to Reveal.js HTML
    subprocess.run(["manim-slides", "convert", "--offline", "PubQuiz", html_file], check=True)
    
    # Read Slide Metadata
    slide_metadata = json.loads(
        Path(SLIDE_METADATA_FILE).read_text(
            encoding="utf-8"
        )
    )

    # Read generated HTML and inspect actual <section> count
    html_path = Path(html_file)
    content = html_path.read_text(encoding="utf-8")
    safe_title = html.escape(quiz_data["title"])
    content = re.sub(
        r"<title>.*?</title>",
        f"<title>{safe_title}</title>",
        content,
        count=1,
        flags=re.DOTALL,
    )

    # Map logical slide numbers (0-based) to question and answer media
    slide_idx = 1  # 0 = Title slide
    for round_data in quiz_data["rounds"]:
        slide_idx += 1  # Round intro
        slide_idx += len(round_data["questions"])
        slide_idx += 1  # Intermission
        slide_idx += len(round_data["questions"])  # Answer slides

    logical_media_map = get_media_slide_map(quiz_data["rounds"])

    # Count actual leaf <section> slides in Reveal.js HTML
    # (manim-slides generates 1 <section data-background-video=...> per next_slide())
    sections = list(re.finditer(r"<section\b[^>]*>", content))
    total_html_slides = len(sections)
    total_logical_slides = slide_idx

    # Calculate multiplier (1 if skip_reversing worked cleanly, 2 if forward+reverse sections exist)
    step = max(1, round(total_html_slides / max(1, total_logical_slides)))

    js_media_map = {}
    for logical_idx, item in logical_media_map.items():
        actual_idx = logical_idx * step
        js_media_map[actual_idx] = item
        js_media_map[actual_idx]["media_top_vh"] = (slide_metadata.get(str(logical_idx), {}).get("media_top_vh", 26))

    # Inject a floating overlay outside .slides controlled by Reveal.on('slidechanged')
    overlay_code = f"""
    <div id="quiz-media-overlay" style="
        display: none;
        position: fixed;
        top: 26vh;
        bottom: 5vh;
        left: 6vw;
        right: 6vw;
        z-index: 99999;
        align-items: center;
        justify-content: center;
        flex-direction: column;
        pointer-events: none;
        opacity: 0;
    "></div>
    <script>
      (function() {{
        const AUTOPLAY_DELAY_MS = 7000;
        const FADE_SECONDS = {MEDIA_FADE_SECONDS};
        const mediaMap = {json.dumps(js_media_map)};
        const overlay = document.getElementById('quiz-media-overlay');
        let playTimer = null;
        let fadeFrame = null;
        let backgroundVideo = null;
        let backgroundErrorHandler = null;

        function updateMediaOverlay(slideIndex) {{
          if (playTimer) {{
            clearTimeout(playTimer);
            playTimer = null;
          }}
          if (fadeFrame !== null) {{
            cancelAnimationFrame(fadeFrame);
            fadeFrame = null;
          }}
          if (backgroundVideo && backgroundErrorHandler) {{
            backgroundVideo.removeEventListener('error', backgroundErrorHandler);
          }}
          backgroundVideo = null;
          backgroundErrorHandler = null;
          const previousMedia = document.getElementById('quiz-active-media');
          if (previousMedia) previousMedia.pause();
          overlay.style.opacity = '0';
          overlay.innerHTML = '';
          const item = mediaMap[slideIndex];
          if (!item) {{
            overlay.style.display = 'none';
            return;
          }}
          overlay.style.display = 'flex';
          overlay.style.top = item.media_top_vh + "vh";
          overlay.style.bottom = "1vh"
          if (item.type === 'audio') {{
            overlay.innerHTML = `<audio id="quiz-active-media" controls preload="auto" style="
                pointer-events: auto;
                width: min(650px, 80%);
                height: 64px;
                border-radius: 32px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.45);
            ">
            </audio>`;
          }} else if (item.type === 'video') {{
            overlay.innerHTML = `<video id="quiz-active-media" controls playsinline preload="auto" style="
                pointer-events: auto;
                width: auto;
                height: 100%;
                max-width: 100%;
                max-height: 100%;
                object-fit: cover;
                border-radius: 14px;
                background: #000;
                box-shadow: 0 12px 40px rgba(0,0,0,0.65);
            ">
            </video>`;
          }}

          const mediaEl = document.getElementById('quiz-active-media');
          if (mediaEl) {{
            mediaEl.src = item.media;
            mediaEl.style.pointerEvents = 'none';

            function showControls() {{
              if (fadeFrame !== null) cancelAnimationFrame(fadeFrame);
              fadeFrame = null;
              overlay.style.opacity = '1';
              mediaEl.style.pointerEvents = 'auto';
            }}

            const notice = document.createElement('div');
            notice.setAttribute('role', 'status');
            notice.style.cssText = 'display:none; color:white; background:#333; padding:8px 12px; border-radius:6px; margin-top:8px; pointer-events:auto;';
            overlay.appendChild(notice);

            mediaEl.addEventListener('play', () => {{
              if (playTimer !== null) {{
                clearTimeout(playTimer);
                playTimer = null;
              }}
              notice.style.display = 'none';
            }});
            mediaEl.addEventListener('error', () => {{
              if (playTimer !== null) {{
                clearTimeout(playTimer);
                playTimer = null;
              }}
              showControls();
              notice.textContent = 'Could not load this media. Check the file path and format.';
              notice.style.display = 'block';
              console.error('Could not load quiz media:', item.media, mediaEl.error);
            }});

            playTimer = setTimeout(() => {{
              playTimer = null;
              showControls();
              mediaEl.play().catch(err => {{
                if (document.getElementById('quiz-active-media') !== mediaEl) return;
                notice.textContent = 'Autoplay failed. Press play to start the clip.';
                notice.style.display = 'block';
                console.warn('Quiz media autoplay failed:', err);
              }});
            }}, AUTOPLAY_DELAY_MS);

            const background = Reveal.getSlideBackground(slideIndex);
            backgroundVideo = background && background.querySelector('video');
            if (backgroundVideo) {{
              const video = backgroundVideo;
              function updateFade() {{
                const duration = video.duration;
                if (Number.isFinite(duration) && duration > 0) {{
                  const progress = Math.max(0, Math.min(1,
                    (video.currentTime - Math.max(0, duration - FADE_SECONDS)) / FADE_SECONDS
                  ));
                  overlay.style.opacity = String(progress);
                  mediaEl.style.pointerEvents = progress >= 1 ? 'auto' : 'none';
                  if (progress >= 1 || video.ended) {{
                    showControls();
                    return;
                  }}
                }}
                fadeFrame = requestAnimationFrame(updateFade);
              }}
              backgroundErrorHandler = () => {{
                console.warn('Slide animation failed to load; showing media controls.');
                showControls();
              }};
              video.addEventListener('error', backgroundErrorHandler, {{ once: true }});
              if (video.error) backgroundErrorHandler();
              else updateFade();
            }} else {{
              console.warn('Slide animation not found; showing media controls.');
              showControls();
            }}
          }}
        }}

        function initOverlay() {{
          if (typeof Reveal !== 'undefined' && Reveal.isReady()) {{
            updateMediaOverlay(Reveal.getIndices().h);
            Reveal.on('slidechanged', event => updateMediaOverlay(event.indexh));
          }} else {{
            setTimeout(initOverlay, 100);
          }}
        }}
        initOverlay();
      }})();
    </script>
    """

    content = content.replace("</body>", f"{overlay_code}\n</body>", 1)
    html_path.write_text(content, encoding="utf-8")
    print(f"Build complete! Mapped {len(js_media_map)} media slides (step={step})")


if __name__ == "__main__":
    generate_team_sheets(theme=THEME)
    generate_team_sheets(theme=THEME, output_filename="answer_key.pdf", quizmaster=True)
    build_html_with_media()
    bundle_quiz_zip()