"""
Tests for the optional ``limit`` argument of ``Table.search``.

Every test runs against a table backed by the memory storage and a table
backed by the JSON storage.
"""
import inspect

import pytest

from tinydb import TinyDB, where
from tinydb.storages import MemoryStorage
from tinydb.table import Table

HITS = where('kind') == 'hit'


@pytest.fixture
def tables(tmp_path):
    memory_db = TinyDB(storage=MemoryStorage)
    json_db = TinyDB(tmp_path / 'limit.json')

    yield [memory_db.table('docs'), json_db.table('docs')]

    memory_db.close()
    json_db.close()


def fill(table, matching):
    """
    Insert ``matching`` documents that match ``HITS``, numbered in stored
    order, with a non-matching document after each one.
    """
    docs = []
    for n in range(matching):
        docs.append({'kind': 'hit', 'n': n})
        docs.append({'kind': 'miss', 'n': n})

    table.insert_multiple(docs)


def numbers(docs):
    return [doc['n'] for doc in docs]


def limited_search(table, cond, limit):
    assert 'limit' in inspect.signature(Table.search).parameters, \
        'Table.search does not accept a limit argument'

    return table.search(cond, limit=limit)


def test_limit_caps_results_in_stored_order(tables):
    for table in tables:
        fill(table, 10)

        result = limited_search(table, HITS, 3)

        assert len(result) <= 3
        assert numbers(result) == [0, 1, 2]


def test_search_without_limit_returns_all_in_stored_order(tables):
    for table in tables:
        fill(table, 10)

        result = table.search(HITS)

        assert numbers(result) == sorted(numbers(result))
        assert numbers(result) == list(range(10))


def test_limit_above_match_count_returns_all(tables):
    for table in tables:
        fill(table, 2)

        result = limited_search(table, HITS, 5)

        assert numbers(result) == [0, 1]


def test_limit_zero_returns_no_documents(tables):
    for table in tables:
        fill(table, 10)

        result = limited_search(table, HITS, 0)

        assert result == []


def test_negative_limit_raises_value_error(tables):
    for table in tables:
        fill(table, 3)

        with pytest.raises(ValueError):
            limited_search(table, HITS, -1)


def test_limit_equal_to_match_count_returns_all(tables):
    for table in tables:
        fill(table, 2)

        result = limited_search(table, HITS, 2)

        assert numbers(result) == [0, 1]


def test_unlimited_search_after_limited_search_returns_all(tables):
    for table in tables:
        fill(table, 10)

        limited_search(table, HITS, 3)
        result = table.search(HITS)

        assert numbers(result) == list(range(10))


def test_limited_search_after_cached_unlimited_search_is_capped(tables):
    for table in tables:
        fill(table, 10)

        assert len(table.search(HITS)) == 10
        assert HITS in table._query_cache

        result = limited_search(table, HITS, 3)

        assert len(result) <= 3
        assert numbers(result) == [0, 1, 2]
