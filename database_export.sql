BEGIN TRANSACTION;
CREATE TABLE categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
INSERT INTO "categories" VALUES(1,'Classroom');
INSERT INTO "categories" VALUES(2,'Laboratory');
INSERT INTO "categories" VALUES(3,'Furniture');
INSERT INTO "categories" VALUES(4,'Electricity');
INSERT INTO "categories" VALUES(5,'Internet');
CREATE TABLE complaints (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES users(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    location    TEXT NOT NULL,
    priority    TEXT NOT NULL DEFAULT 'Medium' CHECK (priority IN ('Low','Medium','High')),
    status      TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','In Progress','Resolved','Rejected')),
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "complaints" VALUES(1,2,1,'Projector not working','Projector does not switch on during lectures.','Room C-12','High','Resolved','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(2,2,4,'Fan sparking','Ceiling fan sparks when turned on. Safety risk.','Lab 3','High','Resolved','2026-12-13 17:24:11','2026-12-13 17:24:19');
INSERT INTO "complaints" VALUES(3,3,5,'WiFi very slow','Internet drops every few minutes.','Library 1st floor','Medium','Pending','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(4,3,3,'Broken chairs','Four chairs have broken legs.','Room B-04','Low','Pending','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(5,4,2,'Computers not booting','Five PCs show black screen at startup.','CS Lab 1','High','In Progress','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(6,4,4,'Lights flickering','Tube lights flicker all day.','Room A-07','Medium','Resolved','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(7,2,1,'Whiteboard marker missing','No markers or duster available.','Room C-05','Low','Rejected','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(8,3,5,'No WiFi in hostel block','No signal in rooms 20 to 30.','Hostel B','Medium','Pending','2026-12-13 17:24:11','2026-12-13 17:24:11');
INSERT INTO "complaints" VALUES(9,2,2,'Projector in lab flickering','The projector flickers every few seconds and gives students headaches.','CS Lab 2','High','Pending','2026-12-13 17:24:16','2026-12-13 17:24:16');
CREATE TABLE status_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id),
    old_status   TEXT,
    new_status   TEXT NOT NULL,
    remark       TEXT,
    changed_by   INTEGER NOT NULL REFERENCES users(id),
    changed_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "status_history" VALUES(1,1,NULL,'Pending','Complaint submitted',2,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(2,1,'Pending','In Progress','Assigned to maintenance team',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(3,1,'In Progress','Resolved','Fixed and verified',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(4,2,NULL,'Pending','Complaint submitted',2,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(5,2,'Pending','In Progress','Assigned to maintenance team',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(6,3,NULL,'Pending','Complaint submitted',3,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(7,4,NULL,'Pending','Complaint submitted',3,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(8,5,NULL,'Pending','Complaint submitted',4,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(9,5,'Pending','In Progress','Assigned to maintenance team',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(10,6,NULL,'Pending','Complaint submitted',4,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(11,6,'Pending','In Progress','Assigned to maintenance team',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(12,6,'In Progress','Resolved','Fixed and verified',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(13,7,NULL,'Pending','Complaint submitted',2,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(14,7,'Pending','Rejected','Duplicate or out of scope',1,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(15,8,NULL,'Pending','Complaint submitted',3,'2026-12-13 17:24:11');
INSERT INTO "status_history" VALUES(16,9,NULL,'Pending','Complaint submitted',2,'2026-12-13 17:24:16');
INSERT INTO "status_history" VALUES(17,2,'In Progress','Resolved','Electrician replaced the fan',1,'2026-12-13 17:24:19');
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('student', 'admin')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "users" VALUES(1,'System Admin','admin@campus.edu','scrypt:32768:8:1$i2Ym54hdfqK5AHcC$a9ab6fee35c0cb5952e7e005c2e774b9046ed97c78e84ecac3a41039d798a5264e618818eae174ea3df996d230d4360abe410529e840149e9698606c13617db4','admin','2026-12-13 17:24:10');
INSERT INTO "users" VALUES(2,'Ayesha Khan','ayesha@campus.edu','scrypt:32768:8:1$zWC7icImoPi4Uh8V$3547300400bec306e5db653fe3fb2eda162d7680690edff61cf699fdc888cb13e454741e32c6725a1aa27f4d4e8ef1a064221b55fad1b0c3bf847ba552f366c7','student','2026-12-13 17:24:11');
INSERT INTO "users" VALUES(3,'Bilal Ahmed','bilal@campus.edu','scrypt:32768:8:1$bVHws7FhKlrww88j$2b682d0a61694faa91e954f270cddcf4a98aab75ada46b3ba3de2df425edce13d5ed7dbcfd7be8fe4c54f5316e9c1bb92a392de86ef798f7218efd76fea146b1','student','2026-12-13 17:24:11');
INSERT INTO "users" VALUES(4,'Hira Noor','hira@campus.edu','scrypt:32768:8:1$vBMI0SdMtawnfpk6$5c5396f7d4ef5b123d2f01d7257a137377504d975718bebb5928e03aaf820bb4229d83efe957d5bc711b4839a5c7741c90035300f96404c4671647227a9d10a4','student','2026-12-13 17:24:11');
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('categories',10);
INSERT INTO "sqlite_sequence" VALUES('users',5);
INSERT INTO "sqlite_sequence" VALUES('complaints',9);
INSERT INTO "sqlite_sequence" VALUES('status_history',17);
COMMIT;
