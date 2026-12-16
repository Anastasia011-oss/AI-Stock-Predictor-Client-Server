import json
from pathlib import Path


START_BALANCE = 100

TOKEN_COSTS = {
    5: 5,
    10: 10,
    30: 20
}


RESULTS_DIR = Path(__file__).resolve().parent / "results"
BALANCE_FILE = RESULTS_DIR / "token_balances.json"
USAGE_FILE = RESULTS_DIR / "token_usage.json"


def read_json(file_path, default):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if not file_path.exists():
        return default

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return default


def write_json(file_path, data):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def get_balance(user_id):
    balances = read_json(BALANCE_FILE, {})

    if user_id not in balances:
        balances[user_id] = START_BALANCE
        write_json(BALANCE_FILE, balances)

    return balances[user_id]


def get_forecast_cost(horizon):
    if horizon not in TOKEN_COSTS:
        raise ValueError("Invalid forecast period.")

    return TOKEN_COSTS[horizon]


def spend_tokens(user_id, amount):
    balances = read_json(BALANCE_FILE, {})
    current_balance = balances.get(user_id, START_BALANCE)

    if current_balance < amount:
        raise ValueError(
            f"Not enough tokens. Available: {current_balance}, required: {amount}."
        )

    balances[user_id] = current_balance - amount
    write_json(BALANCE_FILE, balances)

    history = read_json(USAGE_FILE, [])

    history.append({
        "user_id": user_id,
        "spent": amount,
        "balance_after": balances[user_id]
    })

    write_json(USAGE_FILE, history)

    return balances[user_id]


def add_tokens(user_id, amount):
    if amount <= 0:
        raise ValueError("Token amount must be positive.")

    balances = read_json(BALANCE_FILE, {})
    current_balance = balances.get(user_id, START_BALANCE)

    balances[user_id] = current_balance + amount
    write_json(BALANCE_FILE, balances)

    return balances[user_id]
