from time import sleep, time
from secrets import token_urlsafe

import click
import os
import re
from flask import current_app
from werkzeug.security import generate_password_hash

from . import mail as post, privacy

from .models import (db, Account, School, Membership, Room, Enrollment, Assignment, Sitting,
                     Response, Study, Rating, Event, Audit, Definition)
from .core import audit_text, portal
from .storage import calculate, publish, expire_due
from .builder import build
from app.assessment.catalog import PAPERS
from app.data.activities import DECKS


@portal.cli.command("provision")
@click.argument("username")
@click.argument("email")
@click.password_option()
def provision(username, email, password):
    if not re.fullmatch("[a-zA-Z0-9_-]{4,40}", username) or len(password)<12 or len(password)>128 or "@" not in email:
        raise click.UsageError("Supply an email and a 12–128 character password.")
    user = Account(username=username.lower(), name=username, role="platform", email=email,
                   password=generate_password_hash(password), verified=True)
    db.session.add(user)
    db.session.flush()
    db.session.add(Audit(actor_id=user.id, action="Provisioned by CLI"))
    db.session.commit()


def keep_erased():
    """Erase again anything a restored backup brought back, then bring the list kept outside the database up to date."""
    path = current_app.config["ERASURE_LEDGER"]
    if not path:
        return None
    again = privacy.reapply(privacy.read_ledger(path))
    privacy.write_ledger(path)
    return again


@portal.cli.command("maintenance")
def maintenance():
    """Close overdue tests, send waiting mail and apply the retention policies. Safe to repeat."""
    results, failed = {}, []
    # Erased accounts come first, so a restored backup is corrected before anything else uses it.
    for name, job in (("erased_again", keep_erased),
                      ("tests", lambda: expire_due(Sitting.query.filter(Sitting.student_id.is_not(None)))),
                      ("cleaned", privacy.clean), ("mail", post.drain)):
        try:
            results[name] = job()
        except Exception as error:
            # One fault must not stop the other jobs. Values could hold personal data, so only the type is reported.
            db.session.rollback()
            current_app.logger.error("Maintenance step %s failed (%s)", name, type(error).__name__)
            failed.append(name)
    privacy.beat("maintenance-failed" if failed else "maintenance", failed or results.get("cleaned"))
    if failed:
        raise click.ClickException("These steps failed: " + ", ".join(failed))


@portal.cli.command("mail")
@click.option("--watch", is_flag=True, help="Keep running and check every 15 seconds.")
def send_mail(watch):
    """Send the account mail that is due."""
    while True:
        try:
            sent, failed = post.drain()
            if sent or failed or not watch:
                click.echo(f"{sent} sent, {failed} not sent.")
        except Exception as error:
            if not watch:
                raise
            db.session.rollback()
            current_app.logger.error("Mail queue stopped (%s)", type(error).__name__)
        db.session.remove()
        if not watch:
            return
        sleep(15)


@portal.cli.command("scrub")
@click.option("--apply", "change", is_flag=True, help="Make the changes. Without it, only the counts are shown.")
def scrub(change):
    """Remove marks from old audit entries, and activity rows that earlier versions wrote."""
    marked = [row for row in Audit.query.filter(db.or_(Audit.action.like("Released %"), Audit.action.like("% marking %")))
              if audit_text(row.action) != row.action]
    for row in marked if change else ():
        row.action = audit_text(row.action)
    events = Event.query.delete() if change else Event.query.count()
    db.session.commit()
    click.echo(f"{len(marked)} audit entries with marks and {events} old activity rows "
               + ("removed." if change else "found. Nothing was changed. Back up the database, then repeat with --apply."))


@portal.cli.command("erasures")
@click.argument("path", type=click.Path(dir_okay=False))
@click.option("--apply", "change", is_flag=True, help="Erase the listed accounts again in this database.")
def erasures(path, change):
    """Write the list of erased accounts to PATH, or after restoring a backup, apply that list."""
    if change:
        if not os.path.exists(path):
            raise click.UsageError("That file does not exist.")
        click.echo(f"{privacy.reapply(privacy.read_ledger(path))} restored accounts erased again.")
    else:
        click.echo(f"{privacy.write_ledger(path, create=True)} entries written.")


def sample():
    return dict(title="Area", description="Plan a class garden.", grade=5, subject="mathematics",
                instructions="Show your reasoning.", minutes=25, questions=[
        dict(section="Garden beds", kind="number", prompt="How many square metres cover a 2 m by 3 m bed?",
             marks=1, answer="6", topic="5.m.area", solution="Multiply the two side lengths."),
        dict(section="Explain", kind="written", prompt="Explain how to measure a rectangular bed.",
             answer="Measure length and width in metres, then multiply.", marks=2,
             rubric="Measure both sides in the same unit.\nMultiply length by width.", topic="5.m.area")])


def seed(secret):
    if not current_app.config["DEVELOPMENT"] or Account.query.first() or School.query.first():
        raise click.UsageError("Use a new, empty development database only.")
    users = {}
    for name, role, grade in [
        ("platform","platform",None), ("principal","school",None), ("director","school",None),
        ("taylor","teacher",None), ("ellis","teacher",None), ("coach","teacher",None),
        ("river","student",5), ("kai4","student",4), ("skye","student",6),
        ("robin","student",6), ("independent","student",4)]:
        users[name] = Account(username=name,name=name.title(),password=generate_password_hash(secret),
                              email=name+"@example.invalid",verified=True,role=role,grade=grade)
    db.session.add_all(users.values())
    db.session.flush()
    def uid(name):
        return users[name].id
    rooms = []
    for name, admin, teacher, grades in [("Blue Bay Primary","principal","taylor",[5,4]),
                                          ("Fern Hill Prep","director","ellis",[6])]:
        school = School(name=name,active=True,description="Fictional demonstration school")
        db.session.add(school)
        db.session.flush()
        for person in (admin,teacher):
            db.session.add(Membership(school_id=school.id,user_id=uid(person),status="active"))
        for grade in grades:
            room = Room(title=f"Grade {grade} · Learning club",grade=grade,owner_id=uid(teacher),
                        school_id=school.id,code=token_urlsafe(10),description="Weekly practice and projects")
            db.session.add(room)
            db.session.flush()
            rooms.append(room)
            for user in users.values():
                if user.grade == grade and user.username!="independent":
                    db.session.add(Enrollment(room_id=room.id,student_id=user.id,status="active"))
    uid5 = uid("river")
    db.session.flush()
    fixtures()
    db.session.add(Sitting(student_id=uid5, token=token_urlsafe(24), edition_id=publish(PAPERS["books-without-the-wait"]).id,
                           started=time()-2000))
    deck = DECKS["g5-mathematics-area"]
    ids = [c["id"] for c in deck["cards"]]
    ratings = {ids[0]:"again",ids[1]:"got"}
    db.session.add(Study(student_id=uid5,deck=deck["id"],version=deck["version"],
        ratings=[Rating(card=k,value=v) for k,v in ratings.items()],
        state=dict(order=ids,index=2,practice=False,ratings=ratings,done=False,version=deck["version"])))
    db.session.add(Audit(actor_id=uid("platform"),action="Fictional demonstration created"))
    db.session.commit()


def fixtures():
    from .builder import build_cards
    from .rooms import distribute
    from .models import Mark
    from .storage import answers, restore
    if Definition.query.filter_by(slug="mvp-area-v1").first():
        return
    def person(name, role):
        return Account.query.filter_by(username=name, role=role, email=name+"@example.invalid").one()
    teacher, learner = person("taylor","teacher"), person("river","student")
    room = Room.query.join(Enrollment).join(School, School.id==Room.school_id).filter(
        School.name=="Blue Bay Primary", Room.grade==5, Room.owner_id==teacher.id,
        Room.archived.is_(False), Enrollment.student_id==learner.id, Enrollment.status=="active").one()
    for slug, data in [
        ("mvp-area-v1", sample()),
        ("deck-area-v1", dict(grade=5,subject="mathematics",title="Measuring Area",theme="Measurement",
            questions=[dict(prompt=q,answer=a) for q,a in [
                ("What unit measures the area of a floor?", "Square metres"),
                ("What is the area of a 4 m by 3 m rectangle?", "12 square metres"),
                ("How do you find the area of a rectangle?", "Multiply length by width.")]])),
        ("mvp-draft-v1", dict(sample(),title="Rectangles"))]:
        content = (build_cards if slug.startswith("deck") else build)(data,slug)
        doc = Definition(slug=slug, owner_id=teacher.id, draft=data,title=content["title"])
        db.session.add(doc)
        db.session.flush()
        if "draft" in slug:
            continue
        version = publish(content,doc)
        distribute(doc,version,[room.id])
        link = Assignment.query.filter_by(edition_id=version.id).one()
        if content["resource"]=="cards":
            ids = [card["id"] for card in content["cards"]]
            for days in (21, 13, 11, 3):
                end = time()-days*86400
                ratings = dict.fromkeys(ids,"got")
                ratings[ids[-1]] = "again"
                db.session.add(Study(student_id=learner.id, deck=slug, version=content["version"],
                    assignment_id=link.id, completed=end, updated=end,
                    ratings=[Rating(card=k,value=v) for k,v in ratings.items()],
                    state=dict(order=ids,index=len(ids)-1,practice=False,ratings=ratings,
                               done=True,version=content["version"])))
            continue
        content = restore(version)
        for days in (23, 16, 10, 8, 2, 1):
            end = time()-days*86400
            row = Sitting(student_id=learner.id, token=token_urlsafe(24), edition_id=version.id,
                          assignment_id=link.id, started=end-300,completed=end)
            row.answers=[Response(question=f"q0{i}", values_map={f"q0{i}.answer":v},flagged=False,revision=1)
                         for i,v in enumerate(["6", "Measure both sides in metres and multiply."],1)]
            if days != 1:
                feedback = dict(scores={"q02.answer":1 if days>10 else 2},comment="Good use of units.")
                row.marking = Mark(teacher_id=teacher.id, draft=feedback, released=feedback,final=False)
            db.session.add(row)
            calculate(row, content, answers(row))
    db.session.add(Audit(actor_id=teacher.id,action="Fictional MVP examples added"))


@portal.cli.command("seed-demo")
@click.option("--fictional", is_flag=True, required=True)
@click.option("--refresh", is_flag=True)
def demo(fictional, refresh):
    url = db.engine.url
    if (os.getenv("ALLOW_DEMO") != "1" or os.getenv("APP_ENV") != "development"
            or not current_app.config["DEVELOPMENT"]
            or (url.get_backend_name() != "sqlite" and
                (url.host not in ("localhost", "127.0.0.1") or not url.database.endswith("_demo")))):
        raise click.UsageError("Use a local development database ending in _demo and enable ALLOW_DEMO.")
    if refresh:
        fixtures()
        db.session.commit()
        click.echo("MVP examples checked.")
        return
    secret = token_urlsafe(18)
    seed(secret)
    click.echo("Fictional demo accounts only. Local password: " + secret)
