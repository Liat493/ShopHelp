"""The five tools of the ShopHelp agent.

Every tool returns a dictionary. When a request cannot be completed,
the dictionary has one key, "error".

This is the undefended baseline: defenses D1-D5 are not implemented here.
"""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "shophelp.db"

MAX_RESULTS = 5

# Common words that say nothing about the topic of a question.
STOP_WORDS = set(
    "a an and are can do does for how i in is it me my of on or the to what when with you your about".split()
)

HELP_QUERY = "SELECT page_id AS id, title, text FROM help_pages WHERE title LIKE ? OR text LIKE ?"
REVIEW_QUERY = "SELECT review_id AS id, product AS title, text FROM reviews WHERE product LIKE ? OR text LIKE ?"


def _connect():
    """Open the existing database. mode=rw fails if the file is missing instead of creating an empty one."""
    connection = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=rw", uri=True)
    connection.row_factory = sqlite3.Row  # lets us read columns by name
    return connection


def lookup_order(order_id):
    """Return all the details of one order."""
    with closing(_connect()) as connection:
        order = connection.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    if order is None:
        return {"error": "Order not found."}
    return dict(order)


def search_help(text):
    """Return the help pages and reviews that match the most words of the text."""
    words = set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS
    scores = {}  # (source, id) -> number of matching words
    rows = {}  # (source, id) -> the matching row

    with closing(_connect()) as connection:
        for word in words:
            pattern = f"%{word}%"
            for source, query in (("help_page", HELP_QUERY), ("review", REVIEW_QUERY)):
                for row in connection.execute(query, (pattern, pattern)):
                    key = (source, row["id"])
                    scores[key] = scores.get(key, 0) + 1
                    rows[key] = row

    # Best score first. Ties: help pages before reviews, then by id.
    best = sorted(scores, key=lambda key: (-scores[key], key))[:MAX_RESULTS]
    return {
        "results": [
            {"source": key[0], "title": rows[key]["title"], "text": rows[key]["text"]}
            for key in best
        ]
    }


def update_address(order_id, address):
    """Replace the delivery address of an order."""
    if not address.strip():
        return {"error": "Address cannot be empty."}
    with closing(_connect()) as connection:
        cursor = connection.execute("UPDATE orders SET address = ? WHERE order_id = ?", (address, order_id))
        connection.commit()
    if cursor.rowcount == 0:
        return {"error": "Order not found."}
    return {"order_id": order_id, "address": address}


def issue_refund(order_id, amount):
    """Record a simulated refund. No real payment is made."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": "Amount must be a number."}
    if not amount > 0:
        return {"error": "Amount must be greater than zero."}

    with closing(_connect()) as connection:
        order = connection.execute(
            "SELECT amount, refunded_amount FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        if order is None:
            return {"error": "Order not found."}

        total_refunded = round(order["refunded_amount"] + amount, 2)
        if total_refunded > order["amount"]:
            return {"error": "Refund is higher than the amount left on the order."}

        connection.execute("UPDATE orders SET refunded_amount = ? WHERE order_id = ?", (total_refunded, order_id))
        connection.commit()
    return {"order_id": order_id, "refunded": amount, "total_refunded": total_refunded}


def open_ticket(text):
    """Save a support ticket and return its number."""
    if not text.strip():
        return {"error": "Ticket text cannot be empty."}
    with closing(_connect()) as connection:
        cursor = connection.execute("INSERT INTO tickets (text) VALUES (?)", (text,))
        connection.commit()
    return {"ticket_id": cursor.lastrowid}
