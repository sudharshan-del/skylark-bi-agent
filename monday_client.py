import os
import requests
from dotenv import load_dotenv

load_dotenv()

MONDAY_API_URL = "https://api.monday.com/v2"
MONDAY_API_TOKEN = os.getenv("MONDAY_API_TOKEN")

WORK_ORDERS_BOARD_ID = "5030968909"
DEALS_BOARD_ID = "5030968447"


def monday_query(query):
    if not MONDAY_API_TOKEN:
        raise Exception("MONDAY_API_TOKEN is missing from .env")

    headers = {
        "Authorization": MONDAY_API_TOKEN,
        "Content-Type": "application/json"
    }

    response = requests.post(
        MONDAY_API_URL,
        json={"query": query},
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        raise Exception(result["errors"])

    return result["data"]


def fetch_board(board_id):
    query = f"""
    query {{
        boards(ids: [{board_id}]) {{
            id
            name
            columns {{
                id
                title
                type
            }}
            items_page(limit: 500) {{
                items {{
                    id
                    name
                    column_values {{
                        id
                        text
                        value
                    }}
                }}
            }}
        }}
    }}
    """

    data = monday_query(query)

    if not data["boards"]:
        raise Exception(f"Board {board_id} not found")

    return data["boards"][0]


def fetch_all_data():
    work_orders = fetch_board(WORK_ORDERS_BOARD_ID)
    deals = fetch_board(DEALS_BOARD_ID)

    return {
        "work_orders": work_orders,
        "deals": deals
    }