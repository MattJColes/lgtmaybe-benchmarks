import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { findUser } from "./users.ts";

function makeDb(): DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec("CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT NOT NULL)");
  const insert = db.prepare("INSERT INTO users VALUES (?, ?)");
  for (const [id, name] of [["u1", "Ada"], ["u2", "Grace_Hopper"], ["u3", "100% Alan"]]) {
    insert.run(id, name);
  }
  return db;
}

assert.deepEqual({ ...findUser(makeDb(), "u1") }, { id: "u1", name: "Ada" });
