package com.looperzone.college;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.view.View;
import android.widget.RemoteViews;
import java.time.LocalDate;
import java.time.LocalTime;
import org.json.*;

/** The home screen widget, and the days marked on it or on a notification while the page is closed. The page prepares the numbers for the next 8 days. */
public class Marks extends AppWidgetProvider {
  private static SharedPreferences prefs(Context c) { return c.getSharedPreferences("college", Context.MODE_PRIVATE); }
  private static JSONArray list(Context c) {
    try { return new JSONArray(prefs(c).getString("marks", "[]")); } catch (JSONException e) { return new JSONArray(); }
  }

  static void show(Context c, String json) {
    if (json.equals(prefs(c).getString("widget", ""))) return;
    prefs(c).edit().putString("widget", json).commit();
    draw(c);
  }

  /** p: present all day, a: leave all day. Only what is still open on that day will be filled by the page. */
  static synchronized void add(Context c, String day, String mark) {
    JSONArray l = list(c);
    for (int i = 0; i < l.length(); i++) if (day.equals(l.optJSONArray(i).optString(0))) return;
    l.put(new JSONArray().put(day).put(mark));
    prefs(c).edit().putString("marks", l.toString()).commit();
    draw(c);
    MainActivity.poke();
  }

  static synchronized String take(Context c) {
    String l = prefs(c).getString("marks", "[]");
    if (!"[]".equals(l)) prefs(c).edit().putString("marks", "[]").commit();
    return l;
  }

  static PendingIntent button(Context c, String day, String mark) {
    Intent i = new Intent(c, Reminder.class).setAction(Reminder.MARK).setData(Uri.parse("mark:" + day + "/" + mark));
    return PendingIntent.getBroadcast(c, 0, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
  }

  @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) { draw(c); }

  /** The page sends every text in the language that was chosen there. */
  private static String say(JSONObject s, String en) { return s == null ? en : s.optString(en, en); }

  static String text(Context c, String en) {
    try { return say(new JSONObject(prefs(c).getString("widget", "{}")).optJSONObject("s"), en); } catch (JSONException e) { return en; }
  }

  static void draw(Context c) {
    AppWidgetManager m = AppWidgetManager.getInstance(c);
    int[] ids = m.getAppWidgetIds(new ComponentName(c, Marks.class));
    if (ids.length == 0) return;
    RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
    v.setOnClickPendingIntent(R.id.box, PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE));
    String big = "College", first = "Open the app to begin", second = "";
    boolean ask = false;
    JSONObject s = null;
    try {
      JSONObject o = new JSONObject(prefs(c).getString("widget", "{}"));
      s = o.optJSONObject("s");
      first = say(s, first);
      if (o.optBoolean("on")) {
        String today = LocalDate.now().toString();
        int a = o.optInt("a"), t = o.optInt("t"), need = o.optInt("need", 75);
        JSONArray l = list(c);
        String mine = "";
        for (int i = 0; i < l.length(); i++) {
          JSONObject d = o.getJSONObject("days").optJSONObject(l.getJSONArray(i).getString(0));
          if (d == null) continue;
          t += d.optInt("w");
          if ("p".equals(l.getJSONArray(i).getString(1))) a += d.optInt("w");
          if (today.equals(l.getJSONArray(i).getString(0))) mine = l.getJSONArray(i).getString(1);
        }
        big = t == 0 ? say(s, "Ready") : String.format(java.util.Locale.ENGLISH, "%.1f%%", a * 100.0 / t).replace(".0%", "%");
        first = t == 0 ? say(s, "Mark your first class") : o.has("sub") ? closest(o, l, s) : room(a, t, need, o.optJSONArray("unit"), s);
        JSONObject d = o.getJSONObject("days").optJSONObject(today);
        if (d == null) second = say(s, "Open the app once");
        else if (!d.optString("h").isEmpty()) second = d.optString("h") + ". " + say(s, "No classes!");
        else if (d.optInt("n") == 0) second = say(s, "No classes today");
        else if (!mine.isEmpty() || d.optInt("w") == 0) second = say(s, "Today is marked");
        else { ask = true; second = next(d.optJSONArray("l"), s); }
        if (ask) {
          v.setOnClickPendingIntent(R.id.yes, button(c, today, "p"));
          v.setOnClickPendingIntent(R.id.no, button(c, today, "a"));
        }
      }
    } catch (JSONException ignored) { }
    v.setTextViewText(R.id.big, big);
    v.setTextViewText(R.id.first, first);
    v.setTextViewText(R.id.second, second);
    v.setTextViewText(R.id.yes, say(s, "I was there"));
    v.setTextViewText(R.id.no, say(s, "Leave"));
    v.setViewVisibility(R.id.ask, ask ? View.VISIBLE : View.GONE);
    m.updateAppWidget(ids, v);
  }

  /** Colleges that check each subject: the one closest to its limit, with the days marked here counted in. */
  private static String closest(JSONObject o, JSONArray marks, JSONObject s) throws JSONException {
    JSONArray subs = o.getJSONArray("sub");
    int worst = Integer.MAX_VALUE;
    String who = "";
    for (int i = 0; i < subs.length(); i++) {
      JSONArray x = subs.getJSONArray(i);
      int a = x.optInt(2), t = x.optInt(3);
      for (int j = 0; j < marks.length(); j++) {
        JSONObject d = o.getJSONObject("days").optJSONObject(marks.getJSONArray(j).getString(0)), w = d == null ? null : d.optJSONObject("s");
        if (w == null) continue;
        t += w.optInt(x.getString(0));
        if ("p".equals(marks.getJSONArray(j).getString(1))) a += w.optInt(x.getString(0));
      }
      if (t == 0) continue;
      int n = left(a, t, x.optInt(4));
      if (n < worst) { worst = n; who = x.getString(1); }
    }
    return (worst > 0 ? say(s, "Can miss #").replace("#", "" + worst) : worst == 0 ? say(s, "Don't miss next") : say(s, "Attend next #").replace("#", "" + -worst)) + ": " + who;
  }

  /** The same sums as COL.room in college.js, in whole numbers: classes that can be missed, or, below 0, classes to attend. */
  static int left(int a, int t, int p) { return a * 100 >= p * t ? (p == 0 ? 0 : a * 100 / p - t) : -((p * t - 100 * a + (100 - p) - 1) / (100 - p)); }

  static String room(int a, int t, int p, JSONArray unit, JSONObject s) {
    String one = unit == null ? "class" : unit.optString(0), many = unit == null ? "classes" : unit.optString(1);
    int n = left(a, t, p);
    if (n >= 0) {
      return n < 1 ? say(s, "Don't miss the next #").replace("#", one) : say(s, "You can miss #").replace("#", n + " " + (n == 1 ? one : many));
    }
    return say(s, "Attend the next #").replace("#", -n + " " + (n == -1 ? one : many));
  }

  private static String next(JSONArray l, JSONObject s) {
    int now = LocalTime.now().toSecondOfDay() / 60;
    for (int i = 0; l != null && i < l.length(); i++) {
      JSONArray x = l.optJSONArray(i);
      int m = x == null ? 0 : x.optInt(0);
      if (m > now) return (m / 60 % 12 == 0 ? 12 : m / 60 % 12) + String.format(java.util.Locale.ENGLISH, ":%02d", m % 60) + (m < 720 ? " AM " : " PM ") + x.optString(1);
    }
    return say(s, "Were you there today?");
  }
}
