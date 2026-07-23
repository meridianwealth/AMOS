from adaptive_apex.math_utils import sigmoid

def pwc_total(pwc_dir:float,pwc_time:float,pwc_avoid:float, w:dict)->float:
    return w["dir"]*pwc_dir + w["time"]*pwc_time + w["avoid"]*pwc_avoid

def edge_score(ev_net_after_costs_r:float, stability:float, consensus:float, overfit_risk:float)->float:
    return sigmoid(ev_net_after_costs_r) * max(0,min(1,stability)) * max(0,min(1,1-consensus)) * max(0,min(1,1-overfit_risk))

def discipline_score(violations:int, late_trades:int, gate_bypasses:int)->int:
    score = 100 - (violations*25 + late_trades*10 + gate_bypasses*100)
    return max(0, min(100, score))
