# College
Attendance, leave planner, exams, marks and CGPA for college students. Free, no ads, no login. The Android app has no internet permission.

- `src/college.js`: the maths, Day order, one-line exams, study plan, the class link and merging. Tests: `node --test test/college.test.js`.
- `src/app.js`: the screens. Test in a browser: `python3 test/ui.py`.
- `src/looper.js`, `looper-theme.css`, `looper-ui.css`, `cat.js`, `when.js`: shared by all Looper Zone apps. After a change run `python3 build.py`.
- The class link carries subjects, timetable, marks setup, holidays and exam dates in the part after `#`, which browsers do not send to the server. Attendance, marks, GPA, goals and ticked topics are never in it. A test checks this.
- A friend who opens a newer link gets only the new dates. Their own numbers stay. Each exam has a time stamp, so an old link cannot undo a newer one.
- `web/`: the web app, copied to the website as `college/app/`.
- `android/`: the Android app. `Reminder.java` asks in the evening and can mark the day from the notification. `Marks.java` is the home screen widget.
- Every push builds an APK (Actions > Build APK). To publish a new version, raise `versionCode` and `versionName` in `android/app/build.gradle` and `version` and `news` in `src/app.js`, then run the workflow by hand.
- Any college: `college.js` has one model for all of them (total marks, tests, assignments, labs, papers of their own kind, pass marks, grade list, semesters or years, weekdays, two weeks or Day order). `FILL` holds ready answers for eight (Anna University both 2025 and 2021), taken from their published rules.
- Two languages: English and Tanglish. The screens are written in English, `lang.js` swaps each text as it appears, `tanglish.js` has the lines. After a new text: run `test/ui.py`, then `node --test test/lang.test.js` lists what has no line yet. What is stored stays in English, so links work between both.
- `python3 test/phone/make.py` runs the Java for alarms, notification buttons and the widget on a computer, with stand-ins for the Android classes. The real phone check is `phone-test.yml`.
