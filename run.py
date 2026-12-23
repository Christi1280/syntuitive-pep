import argparse


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Syntech Academy locally.")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debugging.")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    from dev import app
    from app.platform.models import Account, db
    from sqlalchemy.exc import SQLAlchemyError

    with app.app_context():
        try:
            db.session.execute(db.select(Account.id).limit(1))
        except SQLAlchemyError:
            raise SystemExit("Cannot read the Academy account table. Check DATABASE_URL "
                             "and database permissions before starting.") from None
        print(f"Development database: PostgreSQL / {db.engine.url.database}", flush=True)
    app.run(host="127.0.0.1", port=args.port, debug=args.debug, use_reloader=False)
