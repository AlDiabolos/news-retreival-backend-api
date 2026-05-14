from database import engine, Session
from models import Base

class DBManager:
    def __init__(self):
        self.engine = engine
        self.SessionLocal = Session
        self.session = None

    def __enter__(self):
        self.session = self.SessionLocal()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type:
                self.session.rollback()
            else:
                self.session.commit()
        finally:
            self.session.close()
            self.session = None

    def create_table(self, model_class):
        model_class.__table__.create(bind=self.engine, checkfirst=True)
        print(f"Table '{model_class.__tablename__}' created.")

    def drop_table(self, model_class):
        model_class.__table__.drop(bind=self.engine, checkfirst=True)
        print(f"Table '{model_class.__tablename__}' dropped.")

    def create_all_tables(self):
        Base.metadata.create_all(bind=self.engine)
        print("All tables created.")

    def drop_all_tables(self):
        Base.metadata.drop_all(bind=self.engine)
        print("All tables dropped.")

    def add_instance(self, instance):
        if self.session is None:
            raise RuntimeError("Use within a 'with' block")
        self.session.add(instance)

    def list_all(self, model_class, filters=None):
        if self.session is None:
            raise RuntimeError("Use within a 'with' block")
        query = self.session.query(model_class)
        if filters:
            query = query.filter_by(**filters)
        return query.all()

    def update_instance(self, model_class, filter_kwargs, update_kwargs):
        if self.session is None:
            raise RuntimeError("Use within a 'with' block")
        rows = self.session.query(model_class).filter_by(**filter_kwargs).all()
        for row in rows:
            for key, value in update_kwargs.items():
                setattr(row, key, value)

    def delete_instance(self, model_class, filter_kwargs):
        if self.session is None:
            raise RuntimeError("Use within a 'with' block")
        rows = self.session.query(model_class).filter_by(**filter_kwargs).all()
        for row in rows:
            self.session.delete(row)