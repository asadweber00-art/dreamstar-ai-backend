import math

ACTS = [
    (0.00, 0.12, "OPENING", "Establish the world, introduce the hero and plant the central question."),
    (0.12, 0.28, "INCITING EVENT", "A disruptive event gives the hero a concrete goal."),
    (0.28, 0.48, "JOURNEY", "The hero explores, meets allies and faces escalating obstacles."),
    (0.48, 0.68, "MIDPOINT", "A revelation changes what the hero believes and forces a new plan."),
    (0.68, 0.84, "LOW POINT", "A serious setback tests the hero's values and relationships."),
    (0.84, 0.96, "CLIMAX", "The hero makes a decisive choice and resolves the central conflict."),
    (0.96, 1.00, "RESOLUTION", "Show consequences, emotional closure and a memorable final image."),
]
SHOT_TYPES = [
    "wide establishing shot", "medium character shot", "close-up reaction",
    "over-the-shoulder shot", "tracking shot", "environment detail shot",
    "two-character interaction", "dynamic action shot", "low-angle hero shot",
    "high-angle geography shot", "slow push-in", "lateral dolly movement",
    "foreground-to-background reveal", "point-of-view shot", "silhouette composition",
    "reaction cutaway"
]
BEAT_VARIATIONS = [
    "Change the immediate location and give the action a new visual objective.",
    "Center the scene on a different character's reaction and a new consequence.",
    "Introduce a meaningful prop or environmental obstacle that changes the action.",
    "Shift the emotional tone while advancing the same larger story goal.",
    "Show a cause-and-effect result from an earlier scene, not a repeated setup.",
    "Use a new character pairing and reveal a different piece of information.",
    "Make the environment actively affect the characters' choices.",
    "Build a small reversal that changes who has the advantage.",
    "Focus on a visual discovery that alters the next decision.",
    "Show a relationship change through behavior rather than repeated dialogue.",
    "Use a distinct physical task that creates a new challenge.",
    "End with a new consequence that leads naturally into the next scene."
]
BEAT_PROGRESSIONS = {
    "OPENING": ["Reveal the setting through a moving visual detail.", "Introduce the hero in their ordinary routine.", "Show a meaningful relationship or responsibility.", "Plant a visual clue connected to the coming mystery.", "Let the hero notice something unusual.", "End the opening with a question that invites action."],
    "INCITING EVENT": ["The unusual event interrupts the routine.", "Show the immediate consequences for the hero.", "The hero investigates the source of the disruption.", "A first obstacle blocks the obvious solution.", "An ally or witness provides a useful clue.", "The hero commits to a clear goal."],
    "JOURNEY": ["Begin the journey toward the first objective.", "Reveal a new location with a story-relevant feature.", "Introduce an ally with a distinct point of view.", "A practical obstacle forces a creative solution.", "The team discovers evidence that reframes the problem.", "A rival or danger makes the goal harder.", "The hero helps someone and earns trust.", "A small success creates a larger complication.", "The group disagrees about the next move.", "A discovery points toward the midpoint revelation."],
    "MIDPOINT": ["Present the discovery that changes the story.", "Show the hero testing whether the revelation is true.", "Reveal the cost or hidden meaning of the discovery.", "The original plan becomes impossible.", "The hero forms a new plan with higher stakes."],
    "LOW POINT": ["The new plan encounters its strongest obstacle.", "An important resource or advantage is lost.", "A relationship is strained by a difficult choice.", "The hero faces the consequences of an earlier mistake.", "A quiet moment reveals what matters most.", "The hero chooses to continue despite the risk."],
    "CLIMAX": ["The final plan is put into motion.", "The opposing force responds with a major challenge.", "The hero protects or helps someone at personal cost.", "An ally's earlier contribution becomes essential.", "The hero makes the decisive choice.", "The central conflict reaches its turning point.", "Show the immediate result of the decisive action."],
    "RESOLUTION": ["Let the characters process what has changed.", "Resolve the most important relationship thread.", "Show the world recovering from the conflict.", "Return to an opening image with a changed meaning."],
}

def make_scene_plan(prompt: str, minutes: int, scene_seconds: int, character_bible: str = ""):
    total_seconds = minutes * 60
    count = math.ceil(total_seconds / scene_seconds)
    scenes = []
    for i in range(count):
        start = i * scene_seconds
        duration = min(scene_seconds, total_seconds - start)
        midpoint = (start + duration / 2) / total_seconds
        act_name, act_guidance = next(
            ((name, guidance) for lo, hi, name, guidance in ACTS if lo <= midpoint < hi),
            ("RESOLUTION", ACTS[-1][3])
        )
        sequence = BEAT_PROGRESSIONS[act_name]
        beat_number = sum(1 for s in scenes if s["act"] == act_name)
        beat_cycle = beat_number // len(sequence)
        beat = sequence[beat_number % len(sequence)]
        variation = BEAT_VARIATIONS[beat_cycle % len(BEAT_VARIATIONS)]
        beat = f"{beat} VARIATION {beat_cycle + 1}: {variation}"
        shot = SHOT_TYPES[i % len(SHOT_TYPES)]
        scenes.append({
            "sceneNumber": i + 1,
            "durationSeconds": duration,
            "act": act_name,
            "storyBeat": f"{act_guidance} SCENE ACTION: {beat}",
            "shotType": shot,
            "prompt": (
                f"ORIGINAL STORY: {prompt}\n"
                f"FILM TIMECODE: {start//60:02d}:{start%60:02d}; scene {i+1} of {count}.\n"
                f"ACT: {act_name}. {act_guidance}\n"
                f"THIS SCENE'S UNIQUE STORY ACTION: {beat}\n"
                f"SHOT DESIGN: {shot}. Show a specific visible action, reaction or change that advances this moment. "
                "Do not repeat the previous scene's action or pose.\n"
                f"CHARACTER BIBLE: {character_bible or 'Preserve the exact identity, face, body proportions, clothing and colors established by the reference image.'}\n"
                "VISUAL STYLE: premium cinematic 3D cartoon animation, expressive acting, polished materials, "
                "coherent lighting, cinematic composition and smooth natural motion. No text, subtitles, logos or watermark. "
                "Maintain geography, screen direction, costume, scale and continuity with adjacent scenes."
            )
        })
    return scenes
