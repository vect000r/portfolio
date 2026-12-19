from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from portfolio import cli
from portfolio.blog import tags as blog_tags
from portfolio.db import make_engine
from portfolio.media.cards import ascii_card
from portfolio.media.images import store_image
from portfolio.models import (
    Education,
    Experience,
    MediaAsset,
    Post,
    Project,
    SiteSettings,
    Skill,
    Tag,
)
from portfolio.seed import demo
from portfolio.startup import prepare_database


@pytest.fixture
def db(settings):
    prepare_database(settings)
    engine = make_engine(settings.database_url)
    with Session(engine) as session:
        yield session
    engine.dispose()


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def files(settings):
    return {path.name for path in settings.media_dir.glob("*")}


def test_seed_adds_the_planned_demo_content(db, settings):
    assert demo.seed(db, settings)

    expected = {Project: 4, Skill: 10, Experience: 2, Education: 2, Post: 3, Tag: 3}
    for model, amount in expected.items():
        assert count(db, model) == amount
        assert all(row.is_demo for row in db.scalars(select(model)).unique())
    statuses = sorted(db.scalars(select(Post.status)))
    assert statuses == ["draft", "published", "published"]
    assert len(files(settings)) == 7
    assert db.get(SiteSettings, 1).site_title == "Demo Person"
    assert db.get(SiteSettings, 1).contact_email == ""


def test_every_demo_name_says_it_is_a_demo(db, settings):
    demo.seed(db, settings)

    names = [
        *db.scalars(select(Project.title)),
        *db.scalars(select(Skill.name)),
        *db.scalars(select(Experience.company)),
        *db.scalars(select(Education.school)),
        *db.scalars(select(Post.title)),
        *db.scalars(select(Tag.name)),
    ]
    assert all("demo" in name.lower() or "example" in name.lower() for name in names)
    skills = set(db.scalars(select(Skill.name)))
    assert all(set(project.tags) <= skills for project in db.scalars(select(Project)).unique())


def test_dates_follow_the_day_of_seeding(db, settings):
    demo.seed(db, settings, now=datetime(2040, 6, 15, tzinfo=UTC))

    assert max(db.scalars(select(Experience.start_date))).year == 2038
    published = select(func.max(Post.publish_at))
    assert db.scalar(published) == datetime(2040, 6, 12, tzinfo=UTC)


def test_seeding_twice_adds_nothing(db, settings):
    demo.seed(db, settings)

    assert not demo.seed(db, settings)
    assert count(db, Project) == 4
    assert len(files(settings)) == 7


def test_seed_keeps_existing_rows_and_copy(db, settings):
    db.add(Skill(name="Python (demo)"))
    db.add(Project(title="Mine", slug="demo-tide-tables", short_description="x", github_url="u"))
    db.add(SiteSettings(id=1, site_title="My name"))
    db.commit()

    demo.seed(db, settings)

    assert count(db, Skill) == 10
    assert count(db, Project) == 4
    assert db.get(SiteSettings, 1).site_title == "My name"


def test_purge_removes_demo_content_and_its_files(db, settings):
    demo.seed(db, settings)

    assert demo.purge(db, settings) == 24

    for model in (Project, Skill, Experience, Education, Post, Tag, MediaAsset):
        assert count(db, model) == 0
    assert files(settings) == set()
    assert db.get(SiteSettings, 1).site_title == ""
    assert not demo.has_demo(db)


def test_purge_leaves_the_owners_content_alone(db, settings):
    own = store_image(db, settings.media_dir, ascii_card("own", "own"), "My photo")
    db.add(Skill(name="Go"))
    db.commit()
    demo.seed(db, settings)
    project = db.scalars(select(Project).where(Project.slug == "demo-signal-board")).one()
    project.is_demo = False
    post = db.scalars(select(Post).where(Post.slug == "demo-post-sqlite-is-enough")).one()
    post.is_demo = False
    post.tags = blog_tags.resolve(db, ["Demo databases"])
    db.get(SiteSettings, 1).hero_headline = "My headline"
    db.commit()
    kept = {own.path, project.image.path, post.cover.path}

    demo.purge(db, settings)

    assert [row.slug for row in db.scalars(select(Project)).unique()] == ["demo-signal-board"]
    assert [row.name for row in db.scalars(select(Skill))] == ["Go"]
    assert [row.name for row in db.scalars(select(Tag))] == ["Demo databases"]
    assert count(db, Post) == 1
    assert files(settings) == kept
    assert db.get(SiteSettings, 1).hero_headline == "My headline"


def test_purge_removes_orphaned_demo_images_but_not_linked_ones(db, settings):
    demo.seed(db, settings)
    linked, orphan = [post.cover for post in db.scalars(select(Post)).unique()][:2]
    linked_path, orphan_path = linked.path, orphan.path
    for post in db.scalars(select(Post)).unique().all():
        db.delete(post)
    db.add(Post(slug="mine", title="Mine", body_md=f"![a](/media/{linked_path})"))
    db.commit()

    demo.purge(db, settings)

    assert files(settings) == {linked_path}
    assert orphan_path not in files(settings)


def test_files_are_handed_to_the_data_owner_when_run_as_root(db, settings, monkeypatch):
    changed = []
    monkeypatch.setattr(demo.os, "geteuid", lambda: 0)
    monkeypatch.setattr(demo.os, "chown", lambda path, uid, gid: changed.append(path))

    demo.seed(db, settings)

    assert settings.media_dir in changed
    assert len(changed) == 8


def test_cli_seeds_and_purges(db, settings, monkeypatch, capsys):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(settings.data_dir))

    assert cli.main(["seed", "demo"]) == 0
    assert cli.main(["seed", "demo"]) == 0
    assert cli.main(["seed", "purge-demo"]) == 0

    output = capsys.readouterr().out
    assert "Demo content added" in output
    assert "nothing added" in output
    assert "Removed 24 demo items" in output
