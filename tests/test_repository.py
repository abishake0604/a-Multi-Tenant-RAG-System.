import pytest

from app import repository as repo


@pytest.fixture
def owner(db):
    return repo.create_company(db, "Company A").company_id


@pytest.fixture
def document(db, owner):
    return repo.create_document(db, owner)


def test_company_create_list_and_get(db, owner):
    assert [company.company_id for company in repo.list_companies(db)] == [owner]
    assert repo.get_company(db, owner).company_name == "Company A"

    with pytest.raises(ValueError):
        repo.create_company(db, "  ")


def test_documents_are_isolated_between_companies(db, owner, document):
    other = repo.create_company(db, "Company B").company_id

    assert document.status == "pending_processing"
    assert document.active_version is None
    assert repo.list_documents(db, owner) == [document]
    assert repo.list_documents(db, other) == []
    with pytest.raises(FileNotFoundError):
        repo.get_document(db, other, document.document_id)


def test_version_numbering_and_activation(db, owner, document):
    key = (db, owner, document.document_id)

    first = repo.create_version(*key, "policy_v1.txt", ".txt")
    first.status = "indexed"
    db.flush()
    repo.activate_version(*key, 1)

    second = repo.create_version(*key, "policy_v2.txt", ".txt")
    assert (first.version, second.version) == (1, 2)

    with pytest.raises(ValueError, match="not indexed"):
        repo.activate_version(*key, 2)
    assert document.active_version == 1

    second.status = "indexed"
    db.flush()
    repo.activate_version(*key, 2)
    assert document.active_version == 2

    with pytest.raises(ValueError, match="newer"):
        repo.activate_version(*key, 1)

    assert [item.version for item in repo.list_versions(*key)] == [2, 1]
    assert repo.get_version(*key, 1).original_name == "policy_v1.txt"


def test_create_user_rules(db, owner):
    details = ("A User", " User@Example.com ", "long-password-123")

    assert repo.create_user(db, *details, "super_admin").email == "user@example.com"
    with pytest.raises(ValueError, match="already registered"):
        repo.create_user(db, *details, "super_admin")
    with pytest.raises(ValueError, match="cannot belong"):
        repo.create_user(db, *details, "super_admin", owner)
    with pytest.raises(ValueError, match="Company ID is required"):
        repo.create_user(db, *details, "company_admin")
    with pytest.raises(ValueError, match="12 characters"):
        repo.create_user(db, "A User", "b@example.com", "short", "super_admin")
