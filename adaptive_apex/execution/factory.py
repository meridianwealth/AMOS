from adaptive_apex.execution.coinbase_paper import CoinbasePaperExecutor, CoinbasePaperExecConfig


def build_executor(name: str, config=None):
    name = (name or "").lower()

    if name in ("coinbase", "paper_coinbase"):
        cfg = config or CoinbasePaperExecConfig()
        return CoinbasePaperExecutor(cfg)

    raise ValueError(f"Unknown executor: {name}")