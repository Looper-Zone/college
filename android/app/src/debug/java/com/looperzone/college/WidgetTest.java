package com.looperzone.college;

import android.app.Activity;
import android.appwidget.*;
import android.content.ComponentName;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.FrameLayout;

/** Test build only. Needs: cmd appwidget grantbind --package com.looperzone.college */
public class WidgetTest extends Activity {
  private AppWidgetHost host;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    host = new AppWidgetHost(getApplicationContext(), 7);
    int id = host.allocateAppWidgetId();
    AppWidgetManager m = AppWidgetManager.getInstance(this);
    boolean bound = m.bindAppWidgetIdIfAllowed(id, new ComponentName(this, Marks.class));
    FrameLayout f = new FrameLayout(this);
    f.setBackgroundColor(0xFF7FA6C9);
    if (bound) {
      AppWidgetHostView v = host.createView(getApplicationContext(), id, m.getAppWidgetInfo(id));
      float d = getResources().getDisplayMetrics().density;
      f.addView(v, new FrameLayout.LayoutParams(Math.round(270 * d), Math.round(150 * d), Gravity.CENTER));
      host.startListening();
    }
    setTitle(bound ? "bound" : "not bound");
    setContentView(f);
  }

  @Override protected void onDestroy() { super.onDestroy(); host.stopListening(); host.deleteHost(); }
}
