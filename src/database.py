# -*- coding: utf-8 -*-
from pymongo import MongoClient

from src.settings import MONGO_DB, MONGO_URI


def database():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    return client[MONGO_DB]
