import requests

SERVER_URL = "http://127.0.0.1:8000"


def send_request(endpoint, data=None):

    url = SERVER_URL + endpoint

    try:

        if data is None:

            response = requests.post(url)

        else:

            response = requests.post(
                url,
                json=data
            )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.ConnectionError:

        raise Exception(
            "Cannot connect to server. Start the server first."
        )

    except requests.exceptions.HTTPError:

        try:
            error_message = response.json()["detail"]

        except Exception:
            error_message = response.text

        raise Exception(error_message)

    except requests.exceptions.RequestException as error:

        raise Exception(str(error))


def check_server():

    try:

        response = requests.get(
            SERVER_URL + "/health",
            timeout=5
        )

        response.raise_for_status()

        return True

    except requests.exceptions.RequestException:

        return False


def load_stock_data(ticker):

    return send_request(
        "/stock-data",
        {
            "ticker": ticker
        }
    )


def get_forecast(
    ticker,
    horizon,
    model_name
):

    return send_request(
        "/forecast",
        {

            "ticker": ticker,

            "horizon": horizon,

            "model_name": model_name

        }
    )


def compare_stock_models(ticker):

    return send_request(
        "/compare-models",
        {
            "ticker": ticker
        }
    )


def compare_all_companies():

    return send_request(
        "/compare-all"
    )
