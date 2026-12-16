import pandas as pd

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from stock_data import download_stock_data

from predictor import (
    forecast_prices,
    compare_models,
    save_forecast,
    MODEL_IDS
)

from experiments import (
    get_experiments,
    create_experiment,
    update_experiment,
    delete_experiment,
    assign_user
)

from token_manager import (
    get_balance,
    get_forecast_cost,
    spend_tokens,
    add_tokens
)


router = APIRouter()


COMPANIES = [
    "AAPL",
    "MSFT",
    "NVDA"
]


# REQUEST MODELS

class StockRequest(BaseModel):
    ticker: str


class ForecastRequest(BaseModel):
    ticker: str
    horizon: int
    model_name: str
    user_id: str


class ExperimentRequest(BaseModel):
    config: dict


class AssignmentRequest(BaseModel):
    user_id: str
    bucket_index: Optional[int] = None


class ResolveRequest(BaseModel):
    user_id: str


# PREPARE HISTORICAL DATA

def prepare_history(data):

    history = []

    for date, row in data.iterrows():

        history.append({

            "date": date.strftime("%Y-%m-%d"),

            "Open": float(row["Open"]),

            "High": float(row["High"]),

            "Low": float(row["Low"]),

            "Close": float(row["Close"]),

            "Volume": float(row["Volume"])

        })

    return history


# HEALTH CHECK

@router.get("/health")
def health_check():

    return {
        "status": "Server is running"
    }


# LOAD STOCK DATA

@router.post("/stock-data")
def get_stock_data(request: StockRequest):

    try:

        if request.ticker not in COMPANIES:
            raise ValueError("Unknown company.")

        data = download_stock_data(
            request.ticker
        )

        return {

            "ticker": request.ticker,

            "records": len(data),

            "history": prepare_history(data),

            "last_price": float(
                data["Close"].iloc[-1]
            )

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# =====================================
# INTERNAL TOKEN SYSTEM
# =====================================


# GET USER TOKEN BALANCE

@router.get("/tokens/{user_id}")
def get_user_tokens(user_id: str):

    try:

        if not user_id.strip():
            raise ValueError("User ID is required.")

        return {

            "user_id": user_id,

            "balance": get_balance(user_id)

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ADD TOKENS TO USER BALANCE

@router.post("/tokens/{user_id}/add")
def admin_add_tokens(
    user_id: str,
    amount: int
):

    try:

        if not user_id.strip():
            raise ValueError("User ID is required.")

        balance = add_tokens(
            user_id,
            amount
        )

        return {

            "user_id": user_id,

            "added": amount,

            "balance": balance

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# =====================================
# GENERATE FORECAST WITH TOKEN LIMITS
# =====================================


@router.post("/forecast")
def get_forecast(request: ForecastRequest):

    try:

        if request.ticker not in COMPANIES:
            raise ValueError("Unknown company.")

        if request.horizon not in [5, 10, 30]:
            raise ValueError("Invalid forecast period.")

        if request.model_name not in MODEL_IDS:
            raise ValueError("Unknown AI model.")

        if not request.user_id.strip():
            raise ValueError("User ID is required.")

        # CHECK TOKEN COST

        token_cost = get_forecast_cost(
            request.horizon
        )

        # CHECK USER BALANCE

        current_balance = get_balance(
            request.user_id
        )

        if current_balance < token_cost:

            raise ValueError(
                f"Not enough tokens. "
                f"Available: {current_balance}, "
                f"required: {token_cost}."
            )

        # DOWNLOAD STOCK DATA

        data = download_stock_data(
            request.ticker
        )

        # GENERATE FORECAST

        forecast = forecast_prices(
            data["Close"],
            request.horizon,
            request.model_name
        )

        last_price = float(
            data["Close"].iloc[-1]
        )

        # SAVE FORECAST

        save_forecast(
            request.ticker,
            last_price,
            forecast,
            request.model_name
        )

        # SPEND TOKENS AFTER SUCCESSFUL FORECAST

        new_balance = spend_tokens(
            request.user_id,
            token_cost
        )

        # PREPARE FORECAST DATA

        forecast_data = []

        for date, price in forecast.items():

            change = float(price) - last_price

            percent = (
                change / last_price
            ) * 100

            forecast_data.append({

                "date": date.strftime("%Y-%m-%d"),

                "price": float(price),

                "change": change,

                "percent": percent

            })

        return {

            "ticker": request.ticker,

            "model": request.model_name,

            "last_price": last_price,

            "history": prepare_history(data),

            "forecast": forecast_data,

            "tokens_spent": token_cost,

            "token_balance": new_balance

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# COMPARE AI MODELS

@router.post("/compare-models")
def compare_stock_models(request: StockRequest):

    try:

        if request.ticker not in COMPANIES:
            raise ValueError("Unknown company.")

        data = download_stock_data(
            request.ticker
        )

        results = compare_models(
            data["Close"],
            request.ticker
        )

        return {

            "ticker": request.ticker,

            "results": results.to_dict(
                orient="records"
            )

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# COMPARE ALL COMPANIES

@router.post("/compare-all")
def compare_all_companies():

    try:

        all_results = []

        for ticker in COMPANIES:

            data = download_stock_data(ticker)

            results = compare_models(
                data["Close"],
                ticker
            )

            all_results.append(results)

        combined = pd.concat(
            all_results,
            ignore_index=True
        )

        return {

            "results": combined.to_dict(
                orient="records"
            )

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# =====================================
# A/B TESTING ADMIN API
# =====================================


# GET ALL EXPERIMENTS

@router.get("/admin/experiments")
def admin_get_experiments():

    return {
        "experiments": get_experiments()
    }


# CREATE EXPERIMENT

@router.post("/admin/experiments")
def admin_create_experiment(
    request: ExperimentRequest
):

    try:

        experiment = create_experiment(
            request.config
        )

        return {

            "message": "Experiment created successfully.",

            "experiment": experiment

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# UPDATE EXPERIMENT

@router.put("/admin/experiments/{experiment_id}")
def admin_update_experiment(
    experiment_id: str,
    request: ExperimentRequest
):

    try:

        experiment = update_experiment(
            experiment_id,
            request.config
        )

        return {

            "message": "Experiment updated successfully.",

            "experiment": experiment

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# DELETE EXPERIMENT

@router.delete("/admin/experiments/{experiment_id}")
def admin_delete_experiment(
    experiment_id: str
):

    try:

        delete_experiment(experiment_id)

        return {

            "message": "Experiment deleted successfully."

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# MANUAL USER ASSIGNMENT

@router.post("/admin/experiments/{experiment_id}/assign")
def admin_assign_user(
    experiment_id: str,
    request: AssignmentRequest
):

    try:

        return assign_user(
            experiment_id,
            request.user_id,
            request.bucket_index
        )

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# AUTOMATIC USER ASSIGNMENT

@router.post("/experiments/{experiment_id}/resolve")
def resolve_user_experiment(
    experiment_id: str,
    request: ResolveRequest
):

    try:

        return assign_user(
            experiment_id,
            request.user_id
        )

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# TEST EXPERIMENT AND COMPARE MODELS

@router.post("/admin/experiments/{experiment_id}/test")
def admin_test_experiment(
    experiment_id: str,
    request: StockRequest
):

    try:

        experiments = get_experiments()

        experiment = next(
            (
                item for item in experiments
                if item["id"] == experiment_id
            ),
            None
        )

        if experiment is None:
            raise ValueError("Experiment not found.")

        if request.ticker not in COMPANIES:
            raise ValueError("Unknown company.")

        data = download_stock_data(
            request.ticker
        )

        results = compare_models(
            data["Close"],
            request.ticker
        )

        return {

            "experiment_id": experiment_id,

            "ticker": request.ticker,

            "results": results.to_dict(
                orient="records"
            )

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
