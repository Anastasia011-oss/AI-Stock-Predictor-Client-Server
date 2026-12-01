import pandas as pd

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from stock_data import download_stock_data
from predictor import (
    forecast_prices,
    compare_models,
    save_forecast,
    MODEL_IDS
)


router = APIRouter()


COMPANIES = [
    "AAPL",
    "MSFT",
    "NVDA"
]


class StockRequest(BaseModel):

    ticker: str


class ForecastRequest(BaseModel):

    ticker: str
    horizon: int
    model_name: str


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


@router.get("/health")
def health_check():

    return {
        "status": "Server is running"
    }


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


@router.post("/forecast")
def get_forecast(request: ForecastRequest):

    try:

        if request.ticker not in COMPANIES:
            raise ValueError("Unknown company.")

        if request.horizon not in [5, 10, 30]:
            raise ValueError("Invalid forecast period.")

        if request.model_name not in MODEL_IDS:
            raise ValueError("Unknown AI model.")

        data = download_stock_data(
            request.ticker
        )

        forecast = forecast_prices(
            data["Close"],
            request.horizon,
            request.model_name
        )

        last_price = float(
            data["Close"].iloc[-1]
        )

        save_forecast(
            request.ticker,
            last_price,
            forecast,
            request.model_name
        )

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

            "forecast": forecast_data

        }

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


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
