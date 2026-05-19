from adaptive_apex.research.forward_outcomes import compute_forward_outcome

outcome = compute_forward_outcome(
    entry_price=100.0,
    future_prices=[101.0, 102.0, 101.5, 103.0],
    stop_bps=100.0,    # 1%
    target_bps=250.0,  # 2.5%
)

print(outcome)