from pathlib import Path


MEDIA_TYPES = {
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".gif": "image",
    ".webp": "image",
    ".mp3": "audio",
    ".wav": "audio",
    ".ogg": "audio",
    ".m4a": "audio",
    ".mp4": "video",
    ".webm": "video",
    ".mov": "video",
    ".mkv": "video",
}


def get_question_media(item):
    """Return the question media path and its type inferred from the extension."""
    return get_media(item, "question_media")


def get_media(item, field):
    path = item.get(field)
    if not path:
        return None, None
    media_type = MEDIA_TYPES.get(Path(path).suffix.lower())
    if media_type is None:
        raise ValueError(
            f"Cannot determine {field} type from {path!r} "
            f"for {item['q']!r}; use a supported file extension."
        )
    if Path(path).exists():
        return path, media_type
    else:
        if media_type == "image":
            return "assets/placeholder.png", "image"
        elif media_type == "audio":
            return "assets/placeholder.mp3", "audio"
        elif media_type == "video":
            return "assets/placeholder.mp4", "video"
    return None,None


def get_answer_media(item):
    """Return answer media, falling back to question media when absent."""
    if item.get("answer_media"):
        return get_media(item, "answer_media")
    return get_question_media(item)


def get_media_slide_map(quiz_rounds):
    """Map logical slide indices to audio/video question and answer media."""
    slide_idx = 1  # Slide 0 is the main title slide.
    media_map = {}

    for round_data in quiz_rounds:
        slide_idx += 1  # Round intro.
        questions = round_data["questions"]

        for item in questions:
            question_media, question_type = get_question_media(item)
            if question_type in ("audio", "video"):
                media_map[slide_idx] = {
                    "type": question_type,
                    "media": question_media,
                    "answer": False,
                }
            slide_idx += 1

        slide_idx += 1  # Round intermission.
        for item in questions:
            answer_media, answer_type = get_answer_media(item)
            if answer_type in ("audio", "video"):
                media_map[slide_idx] = {
                    "type": answer_type,
                    "media": answer_media,
                    "answer": True,
                }
            slide_idx += 1

    return media_map
