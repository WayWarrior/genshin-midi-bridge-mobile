package com.junliang.midibridge;

import android.app.Application;
import android.os.Build;

/** Initialise once, even if only the accessibility service was restarted. */
public final class BridgeApp extends Application {
 @Override public void onCreate(){
  super.onCreate();
  String version="0.20.0";
  try{version=getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(Exception ignored){}
  BridgeLog.LOG.start(getFilesDir(),"版本 "+version+" / "+Build.MANUFACTURER+" "+Build.MODEL+
   " / Android "+Build.VERSION.RELEASE+" (API "+Build.VERSION.SDK_INT+")");
 }
}
