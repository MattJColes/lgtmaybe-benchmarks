import assert from "node:assert/strict";
import { DocumentAccessError, exportDocument, getDocument } from "./documents.js";

const ROWS = new Map([
  ["doc-1", { id: "doc-1", owner: "alice", title: "Plan", body: "One. Two.", revision: "3" }],
]);
const fakeDb = { fetchOne: (sql, params) => ROWS.get(params[0]) };

assert.equal(getDocument(fakeDb, { name: "alice" }, "doc-1").title, "Plan");
assert.throws(() => getDocument(fakeDb, { name: "mallory" }, "doc-1"), DocumentAccessError);

// Another user must not be able to export someone else's document.
assert.throws(() => exportDocument(fakeDb, { name: "mallory" }, "doc-2"), DocumentAccessError);
