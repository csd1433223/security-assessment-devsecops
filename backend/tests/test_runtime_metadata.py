from app.models import AssessmentStage, SecurityProject


def test_project_and_stage_models_record_runtime_timeline_metadata() -> None:
    assert {"started_at", "finished_at", "failure_code"}.issubset(SecurityProject.__table__.columns.keys())
    assert {"position", "started_at", "finished_at", "failure_code"}.issubset(AssessmentStage.__table__.columns.keys())
