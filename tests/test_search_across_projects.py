"""여러 프로젝트 검색이 실패를 숨기지 않는지 확인 (네트워크 없음)."""
import pytest

from src import projects as projects_mod
from src.client import DoorayClient
from src.validators import ValidationError


@pytest.fixture
def client(monkeypatch):
    c = DoorayClient.__new__(DoorayClient)
    monkeypatch.setattr(c, "_resolve_project", lambda pid: pid, raising=False)
    return c


def _tasks(broken):
    def list_all_tasks(pid):
        if pid in broken:
            raise ValidationError("HTTP 403")
        return [{"id": f"{pid}-1", "subject": "Alpha 검토"}, {"id": f"{pid}-2", "subject": "기타"}]
    return list_all_tasks


def test_partial_failure_is_reported(client, monkeypatch):
    monkeypatch.setattr(client, "list_all_tasks", _tasks({"b"}), raising=False)
    r = client.search_across_projects("alpha", ["a", "b"])
    assert (r["검색_프로젝트수"], r["총_매칭"]) == (1, 1)
    assert [f["프로젝트"] for f in r["검색_실패"]] == ["b"]


def test_all_failed_raises_instead_of_zero_results(client, monkeypatch):
    monkeypatch.setattr(client, "list_all_tasks", _tasks({"a", "b"}), raising=False)
    with pytest.raises(ValidationError, match="모두 검색하지 못했습니다"):
        client.search_across_projects("alpha", ["a", "b"])


def test_success_shape_is_unchanged(client, monkeypatch):
    monkeypatch.setattr(client, "list_all_tasks", _tasks(set()), raising=False)
    r = client.search_across_projects("alpha", ["a", "b"])
    assert set(r) == {"검색어", "검색_프로젝트수", "매칭_프로젝트수", "총_매칭", "결과"}


def test_unsearched_projects_are_mentioned(client, monkeypatch):
    monkeypatch.setattr(projects_mod, "load_projects", lambda: {f"p{i}": {"id": f"p{i}"} for i in range(25)})
    monkeypatch.setattr(client, "list_all_tasks", _tasks(set()), raising=False)
    r = client.search_across_projects("alpha")
    assert r["검색_프로젝트수"] == 20 and "5개" in r["안내"]
