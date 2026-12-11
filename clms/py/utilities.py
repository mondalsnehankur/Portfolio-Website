"""Shared helpers, validation and JSON persistence."""

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class DataStore:
    """Small JSON storage helper. Files are created automatically if missing."""

    @staticmethod
    def load(filename, default):
        path = BASE_DIR / filename
        if not path.exists():
            DataStore.save(filename, default)
            return default
        try:
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            print(f"Warning: Could not read {filename}; using an empty/default dataset.")
            return default

    @staticmethod
    def save(filename, data):
        path = BASE_DIR / filename
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        temporary_path.replace(path)


def read_non_empty(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field cannot be empty.")


def read_int(prompt, minimum=None, maximum=None):
    while True:
        try:
            value = int(input(prompt).strip())
            if minimum is not None and value < minimum:
                print(f"Enter a number greater than or equal to {minimum}.")
                continue
            if maximum is not None and value > maximum:
                print(f"Enter a number less than or equal to {maximum}.")
                continue
            return value
        except ValueError:
            print("Please enter a valid whole number.")


def read_email(prompt="Email: "):
    while True:
        email = read_non_empty(prompt).lower()
        if "@" in email and "." in email.split("@")[-1]:
            return email
        print("Please enter a valid email address.")


def read_password(prompt="Password: "):
    while True:
        password = read_non_empty(prompt)
        if len(password) >= 6:
            return password
        print("Password must contain at least 6 characters.")


def confirm(prompt="Are you sure? (y/n): "):
    return input(prompt).strip().lower() in ("y", "yes")


def pause():
    input("\nPress Enter to continue...")
