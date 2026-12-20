#!/usr/bin/env python3
"""Run production mapping bytecode using the SDK at compile time, and deterministic
window / gesture callback doubles on a JVM. Run build-manual.sh and check-aosp-reuse.sh first.
No device, game or ART required. Optionally point the argument to v0.19's classes."""
from pathlib import Path
import os,sys,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
sdk=Path(os.environ.get("ANDROID_SDK_ROOT",os.environ.get("ANDROID_HOME","")))/"platforms/android-35/android.jar"
out=root/"app/build"
app=out/"manual/classes"
platform=out/"aosp-checks/platform"
assert sdk.exists() and app.exists() and platform.exists(),"Build APK and run check-aosp-reuse.sh first"
stubs={
"android/os/Looper":"""public class Looper {public static Looper getMainLooper(){return null;}}""",
"android/os/Handler":"""import java.util.*;
public class Handler{
 private final Map<Runnable,Long> jobs=new LinkedHashMap<>();
 public Handler(Looper l){}
 public boolean post(Runnable r){r.run();return true;}
 public boolean postDelayed(Runnable r,long ms){return postAtTime(r,SystemClock.now+ms);}
 public boolean postAtTime(Runnable r,long at){jobs.put(r,at);return true;}
 public void removeCallbacks(Runnable r){jobs.remove(r);}
 public void next(){
  Runnable r=Collections.min(jobs.keySet(),Comparator.comparingLong(jobs::get));
  SystemClock.now=Math.max(SystemClock.now,jobs.remove(r));r.run();
 }
}""",
"android/os/Build":"""public class Build {public static String FINGERPRINT="simulated";public static class VERSION{public static int SDK_INT=36;}}""",
"android/util/DisplayMetrics":"""public class DisplayMetrics {public int widthPixels=2400,heightPixels=1080;}""",
"android/view/Display":"""public class Display{public void getRealMetrics(android.util.DisplayMetrics d){}}""",
"android/view/WindowManager":"""public interface WindowManager{Display getDefaultDisplay();}""",
"android/content/SharedPreferences":"""public interface SharedPreferences {
 boolean contains(String k);boolean getBoolean(String k,boolean v);String getString(String k,String v);
 int getInt(String k,int v);float getFloat(String k,float v);
}""",
"android/content/Context":"""public class Context {public static SharedPreferences prefs;
 public SharedPreferences getSharedPreferences(String name,int mode){return prefs;}}""",
"android/widget/Toast":"""public class Toast {public static Toast makeText(android.content.Context x,CharSequence s,int d){return new Toast();}public void show(){}}""",
"android/view/accessibility/AccessibilityNodeInfo":"""public class AccessibilityNodeInfo{
 public static String pkg="com.miHoYo.Yuanshen";public CharSequence getPackageName(){return pkg;}
 public AccessibilityWindowInfo getWindow(){return null;}public void recycle(){}
}""",
"android/view/accessibility/AccessibilityWindowInfo":"""public class AccessibilityWindowInfo{
 public AccessibilityNodeInfo getRoot(){return new AccessibilityNodeInfo();}
 public int getId(){return 1;}public int getType(){return 1;}public int getLayer(){return 1;}
 public boolean isFocused(){return true;}public boolean isActive(){return true;}public void recycle(){}
}""",
"android/accessibilityservice/AccessibilityService":"""import android.view.accessibility.*;import android.os.*;import java.util.*;
public class AccessibilityService extends android.content.Context{
 public List<AccessibilityWindowInfo> getWindows(){return Collections.singletonList(new AccessibilityWindowInfo());}
 public AccessibilityNodeInfo getRootInActiveWindow(){return null;}
 public static class GestureResultCallback{public void onCompleted(GestureDescription g){}public void onCancelled(GestureDescription g){}}
 public GestureResultCallback simCallback;
 public GestureDescription gesture;
 public int submitted;public String behavior="ok";
 public boolean dispatchGesture(GestureDescription g,GestureResultCallback cb,Handler h){
  submitted++;if(behavior.equals("throw"))throw new IllegalStateException("private vendor error");
  if(behavior.equals("reject"))return false;
  simCallback=cb;gesture=g;
  for(int i=0;i<g.getStrokeCount();i++){g.getStroke(i).getId();g.getStroke(i).getContinuedStrokeId();}
  return true;
 }
}""",
"com/junliang/midibridge/BridgeService":"""public class BridgeService{public static BridgeService instance;
 public String inputState="USB"; public MidiFilePlayer filePlayer;}""",
}

stubs["com/junliang/midibridge/MappingChecks"]="""import android.content.*;
import android.os.*;import android.view.*;import android.view.accessibility.*;
import android.accessibilityservice.AccessibilityService.GestureResultCallback;
import java.io.*;import java.lang.reflect.*;import java.util.concurrent.*;
public class MappingChecks {
 static int checks;
 static final BridgeLog log=BridgeLog.LOG;
 static class Prefs implements SharedPreferences{
  public boolean hold=true,verified,calibrated=true;
  public boolean contains(String k){return calibrated;}
  public boolean getBoolean(String k,boolean v){return k.equals("live_hold")?hold:v;}
  public String getString(String k,String v){return verified&&k.equals("live_reuse_verified")?"v18/36/simulated":v;}
  public int getInt(String k,int v){return k.equals("width")?2400:k.equals("height")?1080:v;}
  public float getFloat(String k,float v){return .55f;}
 }
 static final Prefs prefs=new Prefs();
 static void ok(boolean expected,String why){checks++;if(!expected)throw new AssertionError(why+" "+log.description());}
 static Field field(String name)throws Exception{Field f=TouchService.class.getDeclaredField(name);f.setAccessible(true);return f;}
 static Handler handler(TouchService s)throws Exception{return (Handler)field("main").get(s);}
 static TouchService open()throws Exception{
  TouchService instance=new TouchService();field("wm").set(instance,(WindowManager)Display::new);
  instance.setArmed(true);return instance;
 }
 static void play(TouchService t)throws Exception{
  log.count(BridgeLog.Count.INPUT);log.count(BridgeLog.Count.MAPPED);
  t.midiDown(60,7);handler(t).next();
 }
 static boolean free(TouchService t)throws Exception{
  Method ready=TouchService.class.getDeclaredMethod("controlsReady");ready.setAccessible(true);
  return (boolean)ready.invoke(t);
 }
 public static void main(String[] args)throws Exception{
  log.start(new File(args[0]),"JVM simulation");Context.prefs=prefs;
  if(args.length>1){
   BridgeService.instance=new BridgeService();TouchService old=open();
   if(old.armed||!old.status.contains("检测"))throw new AssertionError(old.status);
   System.out.println("v0.19 reproduced: armed=false, "+old.status);return;
  }
  ok(!open().armed&&log.description().contains("音源未启动"),"require service");
  BridgeService.instance=new BridgeService();prefs.calibrated=false;
  ok(!open().armed&&log.description().contains("校准缺失"),"calibration still required");
  prefs.calibrated=true;AccessibilityNodeInfo.pkg="com.private.test";
  ok(!open().armed&&log.description().contains("前台不是目标"),"wrong foreground");
  AccessibilityNodeInfo.pkg="com.miHoYo.Yuanshen";
  TouchService t=open();
  ok(t.armed&&t.status.contains("兼容长按"),"normal game arms before test");
  play(t);ok(t.submitted==1&&t.gesture.getStroke(0).willContinue(),"long press");
  t.midiUp(60);t.simCallback.onCompleted(t.gesture);handler(t).next();
  ok(t.submitted==2&&!t.gesture.getStroke(0).willContinue(),"release");
  t.simCallback.onCompleted(t.gesture);t.stopRealtime();
  ok(log.description().contains("系统完成 1"),"one attack, one final release");
  prefs.verified=true;t=open();ok(t.armed&&t.status.contains("复用长按"),"verified stays reuse");
  play(t);t.simCallback.onCancelled(t.gesture);
  ok(!t.armed&&log.description().contains("取消 1"),"cancelled hold stops session");
  prefs.hold=false;t=open();ok(t.armed&&t.status.contains("短点按"),"tap priority");
  t.behavior="reject";play(t);ok(free(t)&&log.description().contains("拒绝 1"),"rejection leaves menu free");
  t.behavior="throw";play(t);ok(free(t)&&log.description().contains("异常 1"),"submission exception leaves menu free");
  t.behavior="ok";play(t);t.simCallback.onCancelled(t.gesture);
  ok(free(t)&&t.armed&&log.description().contains("取消 1"),"cancellation");
  play(t);GestureResultCallback late=t.simCallback;ok(!free(t),"waiting for callback");
  handler(t).next();ok(!t.armed&&free(t)&&log.description().contains("超时 1"),"timeout leaves menu free");
  t.setArmed(true);play(t);late.onCompleted(null);
  ok(!free(t)&&t.sent==0,"stale callback cannot finish new batch");
  t.simCallback.onCompleted(t.gesture);ok(t.sent==1&&free(t),"tap after timeout");
  t.stopRealtime();CompletableFuture<String> f=new CompletableFuture<>();log.export("ok",f::complete);
  String text=f.get(4,TimeUnit.SECONDS);
  ok(!text.contains("com.private")&&!text.contains("private vendor error"),"private inputs redacted");
  ok(text.contains("兼容长按")&&text.contains("前台不是目标")&&text.contains("短点按未收到系统回调"),"events retained");
  System.out.println("PASS "+checks+" mapping, callback and logging assertions on production TouchService (JVM doubles)");
 }
}"""
with tempfile.TemporaryDirectory() as tmp:
 base=Path(tmp);sources=[]
 for key,body in stubs.items():
  f=base/(key+".java");f.parent.mkdir(exist_ok=True,parents=True)
  f.write_text("package "+key.rsplit("/",1)[0].replace("/",".")+";"+body)
  sources.append(str(f))
 cp=os.pathsep.join(map(str,[base,app,platform,sdk]))
 subprocess.run(["java","com.sun.tools.javac.Main","-source","8","-target","8","-cp",cp,"-d",tmp,*sources],check=True)
 args=[]
 if len(sys.argv)>1:
  cp=os.pathsep.join(map(str,[base,sys.argv[1],app,platform,sdk]))
  args=["old"]
 subprocess.run(["java","-cp",cp,"com.junliang.midibridge.MappingChecks",tmp,*args],check=True)

