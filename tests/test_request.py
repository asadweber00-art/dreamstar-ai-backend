import pytest
from pydantic import ValidationError

from dreamstar_engine.app import GenerateRequest


def test_feature_film_request_defaults_to_thirty_minutes_and_4k():
    request = GenerateRequest(prompt="A cinematic adventure")
    assert request.storyDurationMinutes == 30
    assert request.sceneSeconds == 10
    assert request.quality == "4k"
    assert request.ratio == "16:9"


@pytest.mark.parametrize("minutes", [10, 15, 20, 25, 30, 35, 40, 45])
def test_supported_feature_film_lengths(minutes):
    request = GenerateRequest(prompt="A cinematic adventure", storyDurationMinutes=minutes)
    assert request.storyDurationMinutes == minutes


@pytest.mark.parametrize("minutes", [9, 11, 29, 31, 46, 0, -1])
def test_rejects_runtime_outside_feature_film_target(minutes):
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="A cinematic adventure", storyDurationMinutes=minutes)


@pytest.mark.parametrize("seconds", [6, 7, 8, 9, 10])
def test_supported_internal_scene_lengths(seconds):
    request = GenerateRequest(prompt="A cinematic adventure", sceneSeconds=seconds)
    assert request.sceneSeconds == seconds


@pytest.mark.parametrize("seconds", [5, 11, 0])
def test_rejects_scene_lengths_outside_supported_range(seconds):
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="A cinematic adventure", sceneSeconds=seconds)


def test_accepts_one_reference_image_data_url_or_https_url():
    assert GenerateRequest(
        prompt="A cinematic adventure",
        image="data:image/png;base64,aGVsbG8="
    ).image.startswith("data:image/")
    assert GenerateRequest(
        prompt="A cinematic adventure",
        image="https://example.com/reference.png"
    ).image.startswith("https://")


@pytest.mark.parametrize("image", ["http://example.com/image.png", "data:text/html;base64,abc", "file:///tmp/image.png"])
def test_rejects_non_image_or_non_https_reference(image):
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="A cinematic adventure", image=image)


def test_rejects_prompt_shorter_than_three_characters():
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="no")
