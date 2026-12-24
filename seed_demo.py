"""Optional: fills the database with demo data for screenshots and demonstration."""
import sqlite3
from werkzeug.security import generate_password_hash
import app as cms
cms.init_db()
db = sqlite3.connect(cms.app.config["DATABASE"])
students = [("Ayesha Khan","ayesha@campus.edu"),("Bilal Ahmed","bilal@campus.edu"),("Hira Noor","hira@campus.edu")]
for n,e in students:
    db.execute("INSERT OR IGNORE INTO users(full_name,email,password_hash,role) VALUES (?,?,?, 'student')",
               (n,e,generate_password_hash("student123")))
rows = [  # student, cat, title, location, priority, description, final status
 (2,1,"Projector not working","Room C-12","High","Projector does not switch on during lectures.","Resolved"),
 (2,4,"Fan sparking","Lab 3","High","Ceiling fan sparks when turned on. Safety risk.","In Progress"),
 (3,5,"WiFi very slow","Library 1st floor","Medium","Internet drops every few minutes.","Pending"),
 (3,3,"Broken chairs","Room B-04","Low","Four chairs have broken legs.","Pending"),
 (4,2,"Computers not booting","CS Lab 1","High","Five PCs show black screen at startup.","In Progress"),
 (4,4,"Lights flickering","Room A-07","Medium","Tube lights flicker all day.","Resolved"),
 (2,1,"Whiteboard marker missing","Room C-05","Low","No markers or duster available.","Rejected"),
 (3,5,"No WiFi in hostel block","Hostel B","Medium","No signal in rooms 20 to 30.","Pending"),
]
for sid,cat,t,loc,pri,desc,final in rows:
    cur = db.execute("INSERT INTO complaints(student_id,category_id,title,description,location,priority) VALUES (?,?,?,?,?,?)",
                     (sid,cat,t,desc,loc,pri))
    cid = cur.lastrowid
    db.execute("INSERT INTO status_history(complaint_id,old_status,new_status,remark,changed_by) VALUES (?,?,?,?,?)",
               (cid,None,"Pending","Complaint submitted",sid))
    prev = "Pending"
    path = {"Pending":[], "In Progress":["In Progress"], "Resolved":["In Progress","Resolved"], "Rejected":["Rejected"]}[final]
    for s in path:
        db.execute("INSERT INTO status_history(complaint_id,old_status,new_status,remark,changed_by) VALUES (?,?,?,?,1)",
                   (cid,prev,s,{"In Progress":"Assigned to maintenance team","Resolved":"Fixed and verified","Rejected":"Duplicate or out of scope"}[s]))
        prev = s
    db.execute("UPDATE complaints SET status=? WHERE id=?", (final,cid))
db.commit(); db.close()
print("seeded")
