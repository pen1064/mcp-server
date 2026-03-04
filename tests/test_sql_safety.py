import pytest

from src.app.sql_safety import add_limit_if_missing, ensure_readonly_sql, single_statement


def test_single_statement_true():
    assert single_statement("select 1")


def test_single_statement_false_for_multiple():
    assert not single_statement("select 1; select 2")


def test_ensure_readonly_sql_accepts_select_and_with():
    assert ensure_readonly_sql(" select 1 ") == "select 1"
    assert ensure_readonly_sql("WITH cte AS (SELECT 1) SELECT * FROM cte")


@pytest.mark.parametrize("sql", ["delete from t", "insert into t values (1)", "create table x (id int)"])
def test_ensure_readonly_sql_rejects_mutations(sql):
    with pytest.raises(ValueError):
        ensure_readonly_sql(sql)


def test_ensure_readonly_sql_rejects_non_select_start():
    with pytest.raises(ValueError):
        ensure_readonly_sql("explain select 1")


def test_add_limit_if_missing():
    assert add_limit_if_missing("select * from t", 10).endswith("LIMIT 10")
    assert add_limit_if_missing("select * from t limit 5", 10) == "select * from t limit 5"
