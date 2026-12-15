import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { findUser, searchUsers } from "./users.ts";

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

const names = (rows: { name: string }[]) => rows.map((row) => row.name);

assert.deepEqual(names(searchUsers(makeDb(), "da")), ["Ada"]);
assert.deepEqual(names(searchUsers(makeDb(), "_")), ["Grace_Hopper"]);
assert.deepEqual(names(searchUsers(makeDb(), "0%")), ["100% Alan"]);
assert.throws(() => searchUsers(makeDb(), "a", 0), RangeError);
