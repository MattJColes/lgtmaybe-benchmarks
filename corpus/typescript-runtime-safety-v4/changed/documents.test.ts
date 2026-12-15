import assert from "node:assert/strict";
import { DocumentAccessError, exportDocument, getDocument, type Database, type Row } from "./documents.ts";

const rows: Record<string, Row> = {
  "doc-1": { id: "doc-1", owner: "alice", title: "Plan", body: "One. Two.", revision: "3" },
};

const fakeDb: Database = {
  fetchOne: async (_sql, params) => rows[params[0] as string],
  fetchAll: async () => [],
};

assert.equal((await getDocument(fakeDb, { name: "alice" }, "doc-1")).title, "Plan");

await assert.rejects(getDocument(fakeDb, { name: "mallory" }, "doc-1"), DocumentAccessError);

await assert.rejects(exportDocument(fakeDb, { name: "mallory" }, "doc-2"), DocumentAccessError);
