import pytest
from pydantic import ValidationError

from tests.conftest import load_service


@pytest.fixture(scope="module")
def workflow():
    return load_service("ai-service", fresh=True).ai_worker.__globals__


def sample_catalog(variant_id):
    return [{"id": "product-1", "name": "Áo demo", "status": "ACTIVE", "deleted_at": None,
             "variants": [{"id": variant_id, "name": "M - Đen", "price": 150000, "stock": 5, "deleted_at": None}]}]


def test_ai_schema_is_closed_and_requires_all_fields(workflow):
    schema = workflow["response_schema"]()
    assert set(schema["required"]) == set(schema["properties"])
    assert "additionalProperties" not in schema["properties"]
    with pytest.raises(ValidationError):
        workflow["GeminiDecision"](intent="other", action="HANDOFF", reply=None, needs_human=True,
                                   handoff_reason="unknown", faq_id=None, extracted_order={"items": []},
                                   unexpected="not allowed")


def test_flow_uses_catalog_snapshot_and_rejects_invalid_stock(workflow):
    variant_id = "123e4567-e89b-42d3-a456-426614174000"
    extracted = workflow["ExtractedOrder"](items=[{"variant_id": variant_id, "quantity": 2}],
        customer_name="Lan", phone_number="0987654321", address="123 Test Street", note=None,
        target_order_id=None)
    flow = workflow["merge_flow"]({}, extracted, sample_catalog(variant_id))
    assert flow["items"][0]["unit_price"] == 150000
    assert flow["items"][0]["stock"] == 5
    assert flow["items"][0]["product_name"] == "Áo demo"
    too_many = workflow["ExtractedOrder"](items=[{"variant_id": variant_id, "quantity": 6}],
        customer_name=None, phone_number=None, address=None, note=None, target_order_id=None)
    with pytest.raises(ValueError, match="INSUFFICIENT_STOCK"):
        workflow["merge_flow"]({}, too_many, sample_catalog(variant_id))


def test_order_confirmation_requires_explicit_affirmative_and_faq_is_db_grounded(workflow):
    assert workflow["is_affirmative"]("Dạ ạ")
    assert workflow["is_affirmative"]("Xác nhận!")
    assert not workflow["is_affirmative"]("Không, đổi địa chỉ")
    faq = {"id": "faq-1", "question": "Có size M?", "answer": "Còn size M.",
           "trigger_keywords": ["size M", "kích cỡ M"]}
    assert workflow["keyword_faq"]("Shop còn size M không?", [faq]) == faq
    assert workflow["keyword_faq"]("Chính sách chưa có trong FAQ", [faq]) is None
    assert workflow["render_created_order"]({"order_code": "DH-1", "total_amount": 360000}, None).find("360.000 ₫") >= 0
    answer = workflow["render_created_order"]({"order_code": "DH-1", "total_amount": 360000},
        {"bank_name": "Demo Bank", "account_number": "123456", "account_holder": "SELLER"})
    assert "123456" in answer and "DH-1" in answer and "chờ người bán xác nhận" in answer


def test_ai_action_requires_a_timezone_aware_deadline():
    from datetime import datetime, timezone
    from uuid import uuid4

    action_input = load_service("conversation-service", fresh=True).AIActionInput
    base = {
        "incoming_message_id": str(uuid4()),
        "action_id": str(uuid4()),
        "expected_generation": 1,
        "reply": "Shop đang kiểm tra giúp bạn.",
    }
    with pytest.raises(ValidationError):
        action_input.model_validate(base)
    with pytest.raises(ValidationError):
        action_input.model_validate({**base, "deadline_at": "2026-12-03T12:00:00"})

    valid = action_input.model_validate({
        **base, "deadline_at": datetime.now(timezone.utc).isoformat(),
    })
    assert valid.deadline_at.tzinfo is not None
