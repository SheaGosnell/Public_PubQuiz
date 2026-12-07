import json
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

DEFAULT_THEME = {
    "logo_left": "assets/pub_logo.png",
    "logo_right": "assets/sponsor_logo.png",
    "logo_height": 0.75,
    "logo_margin": 0.35,
    "accent_color": "#8c2d19",
    "text_color": "#1f2421",
    "muted_color": "#5c6760",
}


def _draw_header(
    c,
    width,
    height,
    margin,
    quiz_title,
    quiz_subtitle,
    banner_text,
    active_theme,
    accent_color,
    muted_color,
):
  """Draws the logos, main title, subtitle, and accent banner on any page."""
  pub_logo_path = active_theme.get("logo_left")
  sponsor_logo_path = active_theme.get("logo_right")
  logo_h = active_theme.get("logo_height", 0.75) * inch
  logo_w = logo_h * 2.0
  logo_margin = active_theme.get("logo_margin", 0.35) * inch

  header_top = height - logo_margin

  # Left: Pub Logo
  if pub_logo_path and os.path.exists(pub_logo_path):
    c.drawImage(
        pub_logo_path,
        logo_margin,
        header_top - logo_h,
        width=logo_w,
        height=logo_h,
        preserveAspectRatio=True,
        anchor="nw",
        mask="auto",
    )
  else:
    c.setStrokeColor(muted_color)
    c.rect(logo_margin, header_top - logo_h, logo_w, logo_h, stroke=1, fill=0)
    c.setFillColor(muted_color)
    c.setFont("Helvetica", 8)
    c.drawCentredString(
        logo_margin + logo_w / 2, header_top - logo_h / 2, "[PUB LOGO]"
    )

  # Right: Sponsor Logo
  sponsor_x = width - logo_margin - logo_w
  if sponsor_logo_path and os.path.exists(sponsor_logo_path):
    c.drawImage(
        sponsor_logo_path,
        sponsor_x,
        header_top - logo_h,
        width=logo_w,
        height=logo_h,
        preserveAspectRatio=True,
        anchor="ne",
        mask="auto",
    )
  else:
    c.setStrokeColor(muted_color)
    c.rect(sponsor_x, header_top - logo_h, logo_w, logo_h, stroke=1, fill=0)
    c.setFillColor(muted_color)
    c.setFont("Helvetica", 8)
    c.drawCentredString(
        sponsor_x + logo_w / 2, header_top - logo_h / 2, "[SPONSOR LOGO]"
    )

  # Center: Title (Accent Color) & Subtitle
  c.setFillColor(accent_color)
  c.setFont("Helvetica-Bold", 18)
  title_y = header_top - 22 if quiz_subtitle else header_top - 30
  c.drawCentredString(width / 2, title_y, quiz_title.upper())

  if quiz_subtitle:
    c.setFillColor(muted_color)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width / 2, title_y - 17, quiz_subtitle)

  # Accent Banner
  banner_y = header_top - logo_h - 32
  c.setFillColor(accent_color)
  c.rect(margin, banner_y, width - 2 * margin, 26, stroke=0, fill=1)

  c.setFillColor(colors.white)
  c.setFont("Helvetica-Bold", 13)
  c.drawCentredString(width / 2, banner_y + 8, banner_text.upper())

  return banner_y


def _draw_cover_sheet(
    c,
    width,
    height,
    margin,
    quiz_title,
    quiz_subtitle,
    rounds,
    num_jokers,
    active_theme,
    accent_color,
    text_color,
    muted_color,
):
  """Draws Page 1: Team Registration & Round / Joker Selection Cover Sheet."""
  banner_y = _draw_header(
      c,
      width,
      height,
      margin,
      quiz_title,
      quiz_subtitle,
      "TEAM REGISTRATION & ROUND OVERVIEW",
      active_theme,
      accent_color,
      muted_color,
  )

  full_width = width - 2 * margin
  c.setLineWidth(1)

  # --- 1. TEAM NAME BOX ---
  team_y = banner_y - 42
  c.setFillColor(text_color)
  c.setFont("Helvetica-Bold", 12)
  c.drawString(margin, team_y + 9, "TEAM NAME:")

  c.setStrokeColor(text_color)
  c.setFillColor(colors.white)
  c.rect(margin + 88, team_y, full_width - 88, 28, stroke=1, fill=1)

  # --- 2. ROUNDS LIST (WITH OPTIONAL JOKER CHECKBOXES) ---
  rounds_section_top = team_y - 34
  c.setFillColor(accent_color)
  c.setFont("Helvetica-Bold", 12)
  c.drawString(margin, rounds_section_top, "TONIGHT'S ROUNDS")

  has_jokers = isinstance(num_jokers, int) and num_jokers > 0
  if has_jokers:
    joker_word = "JOKER" if num_jokers == 1 else "JOKERS"
    c.setFillColor(text_color)
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(
        width - margin,
        rounds_section_top,
        f"JOKERS AVAILABLE: {num_jokers} (Check {num_jokers} {joker_word} for"
        " double points)",
    )

  table_top = rounds_section_top - 12
  bottom_reserve = 35
  available_h = table_top - margin - bottom_reserve
  num_rounds = max(len(rounds), 1)

  # Header row + round rows
  row_h = min(40, available_h / (num_rounds + 1))
  joker_col_w = 80 if has_jokers else 0
  num_col_w = 36
  title_col_w = full_width - num_col_w - joker_col_w

  # Table Header
  hdr_y = table_top - row_h
  c.setFillColor(accent_color)
  c.setStrokeColor(text_color)
  c.rect(margin, hdr_y, full_width, row_h, stroke=1, fill=1)

  c.setFillColor(colors.white)
  c.setFont("Helvetica-Bold", 10)
  text_offset_y = (row_h / 2) - 4
  c.drawCentredString(margin + num_col_w / 2, hdr_y + text_offset_y, "#")
  c.drawString(margin + num_col_w + 10, hdr_y + text_offset_y, "ROUND TOPIC")
  if has_jokers:
    c.drawCentredString(
        margin + num_col_w + title_col_w + joker_col_w / 2,
        hdr_y + text_offset_y,
        "PLAY JOKER",
    )

  # Round Rows
  for idx, r_data in enumerate(rounds):
    ry = hdr_y - ((idx + 1) * row_h)
    r_title = r_data.get("round_title", f"Round {idx + 1}")

    c.setStrokeColor(text_color)
    c.setFillColor(colors.white)
    c.rect(margin, ry, num_col_w, row_h, stroke=1, fill=1)
    c.rect(margin + num_col_w, ry, title_col_w, row_h, stroke=1, fill=1)

    c.setFillColor(text_color)
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(
        margin + num_col_w / 2, ry + text_offset_y, f"{idx + 1}"
    )

    c.setFont("Helvetica", 11)
    c.drawString(margin + num_col_w + 10, ry + text_offset_y, r_title)

    if has_jokers:
      jx = margin + num_col_w + title_col_w
      c.setFillColor(colors.white)
      c.rect(jx, ry, joker_col_w, row_h, stroke=1, fill=1)

      # Centered Joker Checkbox
      cb_size = min(18, row_h * 0.55)
      cb_x = jx + (joker_col_w - cb_size) / 2
      cb_y = ry + (row_h - cb_size) / 2
      c.setLineWidth(1.2)
      c.rect(cb_x, cb_y, cb_size, cb_size, stroke=1, fill=0)
      c.setLineWidth(1)

  # --- 3. FOOTER ---
  c.setFont("Helvetica-Oblique", 9)
  c.setFillColor(muted_color)
  footer_msg = (
      "Please hand your completed cover sheet to the quizmaster before Round 1"
      " begins."
      if has_jokers
      else (
          "Please hand your completed team registration sheet to the"
          " quizmaster."
      )
  )
  c.drawCentredString(width / 2, margin - 12, footer_msg)
  c.showPage()

def _draw_fitted_text(c, text, x, y, width, max_font=11, min_font=7):
    """Draw text inside a box, shrinking font if needed."""
    font_size = max_font

    while font_size > min_font:
        if c.stringWidth(text, "Helvetica", font_size) <= width:
            break
        font_size -= 0.5

    c.setFont("Helvetica", font_size)
    c.setFillColor(colors.black)
    c.drawString(x, y, text)

def generate_team_sheets(
    json_path="questions.json",
    output_filename="team_sheets.pdf",
    theme=None,
    quizmaster = False,
):
  active_theme = {**DEFAULT_THEME, **(theme or {})}

  with open(json_path, "r", encoding="utf-8") as f:
    quiz_data = json.load(f)

  c = canvas.Canvas(output_filename, pagesize=A4)
  width, height = A4  # 595.27 x 841.89 points
  margin = 40

  quiz_title = quiz_data.get("title", "TRIVIA NIGHT")
  quiz_subtitle = quiz_data.get("subtitle", "")
  rounds = quiz_data.get("rounds", [])
  num_jokers = quiz_data.get("jokers", 0)

  accent_color = colors.HexColor(active_theme["accent_color"])
  text_color = colors.HexColor(active_theme["text_color"])
  muted_color = colors.HexColor(active_theme["muted_color"])

  # --- PAGE 1: COVER SHEET ---
  _draw_cover_sheet(
      c,
      width,
      height,
      margin,
      quiz_title,
      quiz_subtitle,
      rounds,
      num_jokers,
      active_theme,
      accent_color,
      text_color,
      muted_color,
  )

  # --- PAGES 2+: INDIVIDUAL ROUND ANSWER SHEETS ---
  for idx, round_data in enumerate(rounds):
    round_title = round_data.get("round_title", f"Round {idx + 1}")
    if quizmaster:
        round_title += " - ANSWER KEY"
    num_questions = len(round_data.get("questions", []))

    banner_y = _draw_header(
        c,
        width,
        height,
        margin,
        quiz_title,
        quiz_subtitle,
        round_title,
        active_theme,
        accent_color,
        muted_color,
    )

    # Team Name & Score Boxes
    info_y = banner_y - 34
    c.setFillColor(text_color)
    c.setStrokeColor(text_color)
    c.setLineWidth(1)

    c.setFont("Helvetica-Bold", 11)
    c.drawString(margin, info_y + 8, "TEAM NAME:")

    c.setFillColor(colors.white)
    c.rect(margin + 80, info_y, width - 2 * margin - 170, 24, stroke=1, fill=1)

    score_box_x = width - margin - 80
    c.setFillColor(text_color)
    c.drawString(score_box_x, info_y + 8, "SCORE:")

    c.setFillColor(colors.white)
    c.rect(score_box_x + 48, info_y, 32, 24, stroke=1, fill=1)

    # Answer Boxes (Single Column)
    grid_top = info_y - 20
    full_width = width - 2 * margin
    bottom_reserve = 30
    available_h = grid_top - margin - bottom_reserve

    row_spacing = min(52, available_h / max(num_questions, 1))
    box_height = row_spacing * 0.80
    badge_w = 32

    questions = round_data.get("questions", [])

    for i, question in enumerate(questions):
        x = margin
        y = grid_top - (i * row_spacing) - box_height

        c.setFillColor(accent_color)
        c.setStrokeColor(text_color)
        c.rect(x, y, badge_w, box_height, stroke=1, fill=1)

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString(
            x + badge_w / 2,
            y + (box_height / 2) - 4,
            f"{i + 1}"
        )
        c.setFillColor(colors.white)
        c.setStrokeColor(text_color)
        c.rect(
            x + badge_w,
            y,
            full_width - badge_w,
            box_height,
            stroke=1,
            fill=1,
        )
        # Quizmaster mode: print answer in box
        if quizmaster:
            answer = str(question.get("a", "")).strip()
            _draw_fitted_text(
                c,
                answer,
                x + badge_w + 8,
                y + (box_height / 2) - 4,
                full_width - badge_w - 16,
            )

    # Footer
    c.setFont("Helvetica-Oblique", 9)
    c.setFillColor(muted_color)
    c.drawCentredString(
        width / 2,
        margin - 12,
        "Please hand your sheet to the quizmaster at the end of the round.",
    )

    c.showPage()

  c.save()
  print(
      f"Generated {output_filename} (1 cover sheet + {len(rounds)} round"
      " sheets)."
  )


if __name__ == "__main__":
  generate_team_sheets()
  generate_team_sheets(output_filename="answer_key.pdf", quizmaster=True)
