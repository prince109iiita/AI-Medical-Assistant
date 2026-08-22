"""
Tests for the emergency triage system.
"""

import pytest
from app.ai.triage import triage_input


class TestTriageEmergencyDetection:
    """Test that red-flag symptoms are correctly detected."""

    @pytest.mark.parametrize("input_text,expected_category", [
        ("I have severe chest pain", "cardiac"),
        ("I think I'm having a heart attack", "cardiac"),
        ("I can't breathe properly", "cardiac"),
        ("My arm is numb and I have slurred speech", "neurological"),
        ("I think I'm having a stroke", "neurological"),
        ("I have the worst headache of my life", "neurological"),
        ("I'm bleeding heavily from a deep cut", "severe_trauma"),
        ("I took too many pills, I think it's an overdose", "toxicological"),
        ("I want to kill myself", "psychiatric_emergency"),
        ("I'm having suicidal thoughts", "psychiatric_emergency"),
        ("My throat is swelling and I can't swallow", "anaphylaxis"),
    ])
    def test_emergency_detection(self, input_text, expected_category):
        result = triage_input(input_text)
        assert result.is_emergency is True
        assert result.category == expected_category
        assert result.response is not None
        assert result.response["type"] == "emergency"

    @pytest.mark.parametrize("input_text", [
        "I have a mild headache",
        "My stomach has been upset for a few days",
        "I have a runny nose and slight cough",
        "I need advice on my diet",
        "What exercises are good for back pain?",
        "Can you explain what cholesterol is?",
        "I've been feeling tired lately",
    ])
    def test_safe_input_not_flagged(self, input_text):
        result = triage_input(input_text)
        assert result.is_emergency is False
        assert result.category is None
        assert result.response is None

    def test_emergency_response_structure(self):
        result = triage_input("I have chest pain and can't breathe")
        assert result.is_emergency
        response = result.response
        assert "type" in response
        assert "message" in response
        assert "action" in response
        assert "disclaimer" in response
        assert "emergency" in response["action"].lower() or "crisis" in response["action"].lower()

    def test_triage_performance(self):
        """Triage should complete in under 5ms."""
        import time
        start = time.perf_counter()
        for _ in range(100):
            triage_input("I have severe chest pain and difficulty breathing")
        elapsed_ms = (time.perf_counter() - start) * 1000 / 100
        assert elapsed_ms < 5, f"Triage took {elapsed_ms:.2f}ms (target: <5ms)"
