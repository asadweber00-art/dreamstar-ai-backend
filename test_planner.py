from dreamstar_engine.planner import make_scene_plan

def test_30_minutes_at_10_seconds_is_180_scenes():
    scenes=make_scene_plan("A story",30,10,"Sheru: red scarf")
    assert len(scenes)==180
    assert sum(x["durationSeconds"] for x in scenes)==1800
    assert scenes[0]["sceneNumber"]==1 and scenes[-1]["sceneNumber"]==180
    assert "Sheru" in scenes[0]["prompt"]

def test_45_minutes_at_10_seconds_is_270_scenes():
    scenes=make_scene_plan("A story",45,10)
    assert len(scenes)==270
    assert sum(x["durationSeconds"] for x in scenes)==2700

def test_all_supported_story_lengths_have_exact_scene_totals():
    for minutes in (10, 15, 20, 25, 30, 35, 40, 45):
        scenes = make_scene_plan("A story", minutes, 10)
        assert len(scenes) == minutes * 6
        assert sum(x["durationSeconds"] for x in scenes) == minutes * 60

def test_final_scene_shortened_to_exact_duration():
    scenes=make_scene_plan("A story",30,7)
    assert sum(x["durationSeconds"] for x in scenes)==1800
    assert scenes[-1]["durationSeconds"]==1
