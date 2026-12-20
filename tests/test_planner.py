from dreamstar_engine.planner import make_scene_plan


def test_thirty_minute_story_has_exact_duration():
    scenes = make_scene_plan("Sheru saves the forest", 30, 10, "Sheru: brown lion cub")
    assert len(scenes) == 180
    assert sum(scene["durationSeconds"] for scene in scenes) == 30 * 60


def test_forty_five_minute_story_has_exact_duration():
    scenes = make_scene_plan("Bunty discovers a hidden city", 45, 10)
    assert len(scenes) == 270
    assert sum(scene["durationSeconds"] for scene in scenes) == 45 * 60


def test_six_second_scenes_do_not_exceed_requested_runtime():
    scenes = make_scene_plan("Rocky and the mountain rescue", 30, 6)
    assert len(scenes) == 300
    assert sum(scene["durationSeconds"] for scene in scenes) == 30 * 60
    assert all(scene["durationSeconds"] == 6 for scene in scenes)


def test_each_scene_has_story_beat_shot_and_character_continuity():
    bible = "Sheru: golden-brown lion cub, blue scarf"
    scenes = make_scene_plan("Sheru protects his village", 30, 10, bible)
    assert all(scene["storyBeat"] for scene in scenes)
    assert all(scene["shotType"] for scene in scenes)
    assert all(bible in scene["prompt"] for scene in scenes)
    assert all("Do not repeat the previous scene's action or pose." in scene["prompt"] for scene in scenes)


def test_final_scene_uses_only_remaining_runtime():
    scenes = make_scene_plan("A short adventure", 30, 7)
    assert sum(scene["durationSeconds"] for scene in scenes) == 1800
    assert scenes[-1]["durationSeconds"] == 1
