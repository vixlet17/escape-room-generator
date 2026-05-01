import json
import os
import time

from config import LOCAL_SAVE_FILE

try:
    from pymongo import MongoClient
except ImportError:
    MongoClient = None


class DatabaseManager:
    def __init__(self):
        self.collection = None
        if MongoClient is None:
            return

        try:
            client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=900)
            client.server_info()
            database = client["haunted_house_game"]
            self.collection = database["players"]
        except Exception:
            self.collection = None

    def is_connected(self):
        return self.collection is not None

    def create_or_update_player(self, name, score, room, inventory):
        player_data = {
            "name": name,
            "score": score,
            "room": room,
            "inventory": inventory,
            "updated_at": time.ctime(),
        }

        self.save_local(player_data)

        if self.is_connected():
            self.collection.update_one({"name": name}, {"$set": player_data}, upsert=True)
            return "mongodb"

        return "local"

    def save_local(self, player_data):
        saves = self.read_local_saves()
        saves[player_data["name"]] = player_data
        with open(LOCAL_SAVE_FILE, "w", encoding="utf-8") as save_file:
            json.dump(saves, save_file, indent=4)

    def read_local_saves(self):
        if not os.path.exists(LOCAL_SAVE_FILE):
            return {}

        try:
            with open(LOCAL_SAVE_FILE, "r", encoding="utf-8") as save_file:
                return json.load(save_file)
        except (OSError, json.JSONDecodeError):
            return {}

    def read_high_scores(self):
        local_scores = list(self.read_local_saves().values())

        if self.is_connected():
            mongo_scores = list(self.collection.find({}, {"_id": 0}))
            all_scores = mongo_scores + local_scores
        else:
            all_scores = local_scores

        all_scores.sort(key=lambda player: player.get("score", 0), reverse=True)
        return all_scores[:5]

    def update_progress(self, name, room):
        saves = self.read_local_saves()
        if name in saves:
            saves[name]["room"] = room
            with open(LOCAL_SAVE_FILE, "w", encoding="utf-8") as save_file:
                json.dump(saves, save_file, indent=4)

        if self.is_connected():
            self.collection.update_one({"name": name}, {"$set": {"room": room}})

    def delete_player(self, name):
        saves = self.read_local_saves()
        deleted_local = name in saves
        if deleted_local:
            del saves[name]
            with open(LOCAL_SAVE_FILE, "w", encoding="utf-8") as save_file:
                json.dump(saves, save_file, indent=4)

        if self.is_connected():
            self.collection.delete_one({"name": name})

        return deleted_local or self.is_connected()
