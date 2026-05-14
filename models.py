# models.py
from sqlalchemy import Column, Integer, String, Text, Date
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    date = Column(Date, nullable=True)
    url = Column(String, unique=True, nullable=False)
    content = Column(Text, nullable=False)

    def __repr__(self):
        return f"<Article(id={self.id}, title='{self.title}', date='{self.date}')>"