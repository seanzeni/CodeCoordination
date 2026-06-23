from app.core.models import Element
from app.services.stats_service import StatsService


def test_unknown_type_defaults_to_jcl_minimum_one_minute() -> None:
    service = StatsService({
        "workload": {
            "type_categories": {"JCL": ["JCL"]},
            "types_per_hour": {"PROD": {"JCL": 60}},
            "default_thread_count": 1
        }
    })

    estimate = service.build_estimate(
        elements=[Element(release="REL", project="100", element="ABC", type="UNKNOWN")],
        mode="PROD",
        thread_count=1
    )

    assert estimate.get("estimated_time") == "00:01"
