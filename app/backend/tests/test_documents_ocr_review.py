from backend.documents import ocr_needs_review


def test_ocr_review_flags_missing_deposit_and_unparseable_amounts():
    # A high page mean does not prove the extracted amounts are usable.
    assert ocr_needs_review("租赁合同：押金待确认，月租金为3500元。", 0.97) is True
    assert ocr_needs_review("月租金为3500元，押金为叁仟伍佰元。", 0.97) is True
    assert ocr_needs_review("月租金为3500元，押金为3500元。", 0.97) is False
    assert ocr_needs_review("押金为3500元。", 0.5) is True


def test_repair_field_covers_repair_wording():
    from backend.documents import extract_fields

    fields = extract_fields([{"text": "乙方负责修复房屋内的设施。"}])
    assert fields["repair"]["value"] is True
