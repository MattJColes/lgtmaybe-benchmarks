import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { findUser } from "./users.js";

function makeDb() {
  const database = new DatabaseSync(":memory:");
  database.exec("CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT NOT NULL)");
  const insert = database.prepare("INSERT INTO users VALUES (?, ?)");
  for (const [id, name] of [["u1", "Ada"], ["u2", "Grace_Hopper"], ["u3", "100% Alan"]]) {
    insert.run(id, name);
  }
  return database;
}

assert.deepEqual({ ...findUser(makeDb(), "u1") }, { id: "u1", name: "Ada" });
