
import os
import json
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(RESULTS_DIR, exist_ok=True)

EXPERIMENTS_FILE = os.path.join(
    RESULTS_DIR,
    "experiments.json"
)

ASSIGNMENTS_FILE = os.path.join(
    RESULTS_DIR,
    "experiment_assignments.json"
)


def read_json(file_path, default):
    if not os.path.exists(file_path):
        return default

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )


def get_experiments():
    return read_json(EXPERIMENTS_FILE, [])


def get_assignments():
    return read_json(ASSIGNMENTS_FILE, {})


def validate_experiment(config):
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object.")

    experiment_id = config.get("id")
    buckets = config.get("buckets")

    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("Experiment ID is required.")

    if not isinstance(buckets, list) or len(buckets) < 2:
        raise ValueError("At least two buckets are required.")

    total_percentage = 0

    for bucket in buckets:
        percentage = bucket.get("percentage")
        parameters = bucket.get("parameters")

        if not isinstance(percentage, (int, float)):
            raise ValueError("Bucket percentage must be a number.")

        if percentage < 0 or percentage > 100:
            raise ValueError("Bucket percentage must be from 0 to 100.")

        if not isinstance(parameters, dict):
            raise ValueError("Bucket parameters must be an object.")

        model_name = parameters.get("model_name")

        if model_name not in [
            "Chronos-T5 Small",
            "Chronos-Bolt Small"
        ]:
            raise ValueError("Unknown model in bucket parameters.")

        total_percentage += percentage

    if abs(total_percentage - 100) > 0.000001:
        raise ValueError("Bucket percentages must total 100.")

    config["new_users_only"] = bool(
        config.get("new_users_only", True)
    )

    return config


def create_experiment(config):
    config = validate_experiment(config)

    experiments = get_experiments()

    if any(item["id"] == config["id"] for item in experiments):
        raise ValueError("Experiment already exists.")

    experiments.append(config)
    write_json(EXPERIMENTS_FILE, experiments)

    return config


def update_experiment(experiment_id, config):
    config = validate_experiment(config)

    if config["id"] != experiment_id:
        raise ValueError("Experiment ID cannot be changed.")

    experiments = get_experiments()

    for index, item in enumerate(experiments):
        if item["id"] == experiment_id:
            experiments[index] = config
            write_json(EXPERIMENTS_FILE, experiments)
            return config

    raise ValueError("Experiment not found.")


def delete_experiment(experiment_id):
    experiments = get_experiments()

    updated = [
        item for item in experiments
        if item["id"] != experiment_id
    ]

    if len(updated) == len(experiments):
        raise ValueError("Experiment not found.")

    write_json(EXPERIMENTS_FILE, updated)

    assignments = get_assignments()
    assignments.pop(experiment_id, None)

    write_json(ASSIGNMENTS_FILE, assignments)

    return True


def assign_user(experiment_id, user_id, bucket_index=None):
    if not user_id or not user_id.strip():
        raise ValueError("User ID is required.")

    experiments = get_experiments()

    experiment = next(
        (item for item in experiments if item["id"] == experiment_id),
        None
    )

    if experiment is None:
        raise ValueError("Experiment not found.")

    buckets = experiment["buckets"]

    assignments = get_assignments()

    if experiment_id not in assignments:
        assignments[experiment_id] = {}

    experiment_assignments = assignments[experiment_id]

    if user_id in experiment_assignments and bucket_index is None:
        index = experiment_assignments[user_id]
    else:
        if bucket_index is None:
            value = random.random() * 100
            cumulative = 0
            index = len(buckets) - 1

            for i, bucket in enumerate(buckets):
                cumulative += bucket["percentage"]

                if value < cumulative:
                    index = i
                    break
        else:
            if not isinstance(bucket_index, int):
                raise ValueError("Bucket index must be an integer.")

            if bucket_index < 0 or bucket_index >= len(buckets):
                raise ValueError("Invalid bucket index.")

            index = bucket_index

        experiment_assignments[user_id] = index

    write_json(ASSIGNMENTS_FILE, assignments)

    return {
        "experiment_id": experiment_id,
        "user_id": user_id,
        "bucket_index": index,
        "bucket": buckets[index],
        "parameters": buckets[index]["parameters"]
    }
