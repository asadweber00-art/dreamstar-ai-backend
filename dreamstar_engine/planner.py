import math

ACTS = [
    (0.00, 0.12, "OPENING: establish the world, mood, main character and central mystery."),
    (0.12, 0.28, "INCITING EVENT: introduce the problem and a clear reason to act."),
    (0.28, 0.48, "JOURNEY: build discoveries, relationships and escalating obstacles."),
    (0.48, 0.68, "MIDPOINT: reveal a major twist that changes the plan."),
    (0.68, 0.84, "LOW POINT: raise the stakes; show a setback and emotional choice."),
    (0.84, 0.96, "CLIMAX: resolve the central conflict through character decisions."),
    (0.96, 1.00, "ENDING: show consequences and a satisfying final image."),
]
SHOT_TYPES = [
    "wide establishing shot", "medium character shot", "close-up reaction",
    "over-the-shoulder shot", "tracking shot", "environment detail shot",
    "two-character interaction", "dynamic action shot"
]

def make_scene_plan(prompt: str, minutes: int, scene_seconds: int, character_bible: str = ""):
    total_seconds = minutes * 60
    count = math.ceil(total_seconds / scene_seconds)
    scenes = []
    for i in range(count):
        start = i * scene_seconds
        duration = min(scene_seconds, total_seconds - start)
        midpoint = (start + duration / 2) / total_seconds
        act = next((label for lo, hi, label in ACTS if lo <= midpoint < hi), ACTS[-1][2])
        shot = SHOT_TYPES[i % len(SHOT_TYPES)]
        scenes.append({
            "sceneNumber": i + 1,
            "durationSeconds": duration,
            "storyBeat": act,
            "shotType": shot,
            "prompt": (
                f"STORY BRIEF: {prompt}\\nSTORY POSITION: scene {i+1} of {count}; "
                f"{start//60:02d}:{start%60:02d} onward.\\nNARRATIVE BEAT: {act}\\n"
                f"SHOT DESIGN: {shot}. Create a visually distinct shot that advances the story; "
                "show a clear action or emotional change, not a static repeated image.\\n"
                f"CHARACTER CONTINUITY: {character_bible or 'Keep every character visually consistent with the supplied reference image.'}\\n"
                "STYLE: premium cinematic 3D cartoon animation, polished materials, expressive faces, "
                "coherent lighting, cinematic composition. No text, subtitles, logos or watermark. "
                "Keep screen direction, costume, face, scale and environment continuity."
            )
        })
    return scenes
