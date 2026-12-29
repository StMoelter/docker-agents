import {DatabaseSync} from 'node:sqlite';
import assert from 'node:assert/strict';

const db = new DatabaseSync(process.env.HOME + '/.local/share/opencode/opencode.db', {open: true});
if (process.argv[2] === 'seed') {
  // Ausschließlich synthetische Zeilen in einem kurzlebigen Testvolume.
  db.exec(`PRAGMA foreign_keys=OFF;
    INSERT INTO credential(id,integration_id,label,value,active,time_created,time_updated)
    VALUES('fixture','fixture','fixture','{}',1,1,1);
    INSERT INTO session_v2(id,project_id,slug,directory,version,time_created,time_updated)
    VALUES('fixture','fixture','fixture','/tmp','test',1,1);`);
}
for (const table of ['credential', 'session_v2']) {
  const count = db.prepare('SELECT count(*) n FROM ' + table + ' WHERE id=?').get('fixture').n;
  assert.equal(count, process.argv[2] === 'empty' ? 0 : 1);
}
db.close();
