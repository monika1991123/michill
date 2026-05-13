import pytest

from michill_bot.decision_schema import DecisionSchemaError, parse_decision_payload


def test_parse_decision_payload_accepts_valid_json_string():
    payload = parse_decision_payload(
        '{"actions":[{"action":"buy","ticker":"AAA","confidence":0.82,"thesis":"momentum persists","invalidation":"funding spikes","requested_stop_loss_pct":0.08,"requested_take_profit_pct":0.18,"holding_horizon":"6h","risk_note":"size small","experiment_tag":"exp-a"}],"notes":"watch closely"}'
    )

    assert len(payload.actions) == 1
    assert payload.actions[0].action == 'BUY'
    assert payload.actions[0].ticker == 'AAA'
    assert payload.notes == 'watch closely'


def test_parse_decision_payload_rejects_invalid_action():
    with pytest.raises(DecisionSchemaError):
        parse_decision_payload({
            'actions': [
                {
                    'action': 'ADD_MORE',
                    'ticker': 'AAA',
                    'confidence': 0.8,
                    'thesis': 'x',
                    'invalidation': 'y',
                    'requested_stop_loss_pct': 0.08,
                    'requested_take_profit_pct': 0.2,
                    'holding_horizon': '4h',
                    'risk_note': 'z',
                    'experiment_tag': '',
                }
            ]
        })


def test_parse_decision_payload_rejects_confidence_out_of_range():
    with pytest.raises(DecisionSchemaError):
        parse_decision_payload({
            'actions': [
                {
                    'action': 'BUY',
                    'ticker': 'AAA',
                    'confidence': 1.5,
                    'thesis': 'x',
                    'invalidation': 'y',
                    'requested_stop_loss_pct': 0.08,
                    'requested_take_profit_pct': 0.2,
                    'holding_horizon': '4h',
                    'risk_note': 'z',
                    'experiment_tag': '',
                }
            ]
        })
