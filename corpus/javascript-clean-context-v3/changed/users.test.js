import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { findUser, searchUsers } from "./users.js";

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

const names = (rows) => rows.map((row) => row.name);

// A plain substring matches.
assert.deepEqual(names(searchUsers(makeDb(), "da")), ["Ada"]);
// Wildcards in the term match literally.
assert.deepEqual(names(searchUsers(makeDb(), "_")), ["Grace_Hopper"]);
assert.deepEqual(names(searchUsers(makeDb(), "0%")), ["100% Alan"]);
// An out-of-range limit is rejected.
assert.throws(() => searchUsers(makeDb(), "a", 0), RangeError);
