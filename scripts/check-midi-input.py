#!/usr/bin/env python3
"""Run the production BridgeService against deterministic platform/transport doubles.
No radio, ART, Binder, audio hardware or real game is exercised by this check.
"""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'app/build/input-checks'
SRC=OUT/'src';CLASSES=OUT/'classes'
fixtures={
'android/content/Context.java':'''package android.content;import java.io.*;import java.util.*;public class Context {public static final String MIDI_SERVICE="midi",BLUETOOTH_SERVICE="bluetooth",NOTIFICATION_SERVICE="notification",AUDIO_SERVICE="audio";public static final Map<String,Object> services=new HashMap<>();public Object getSystemService(String s){return services.get(s);}public File getFilesDir(){return new File(".");}public android.content.res.AssetManager getAssets(){return new android.content.res.AssetManager();}}''',
'android/content/res/AssetManager.java':'''package android.content.res;import java.io.*;public class AssetManager{public InputStream open(String name)throws IOException{return new ByteArrayInputStream(new byte[0]);}}''',
'android/content/Intent.java':'''package android.content;import java.util.*;public class Intent {private String action;private Map<String,Object> extras=new HashMap<>();public Intent(){}public Intent(Context c,Class<?> cls){}public Intent setAction(String s){action=s;return this;}public String getAction(){return action;}public Intent putExtra(String k,String v){extras.put(k,v);return this;}public Intent putExtra(String k,int v){extras.put(k,v);return this;}public String getStringExtra(String k){return (String)extras.get(k);}public int getIntExtra(String k,int fallback){return extras.containsKey(k)?(Integer)extras.get(k):fallback;}}''',
'android/app/Service.java':'''package android.app;import android.content.*;public class Service extends Context{public static final int START_NOT_STICKY=2;public void onCreate(){}public int onStartCommand(Intent i,int f,int id){return 0;}public void onDestroy(){}public android.os.IBinder onBind(Intent i){return null;}public void stopSelf(){}public void startForeground(int id,Notification n){}}''',
'android/app/Notification.java':'''package android.app;public class Notification{public static class Builder{public Builder(Object c,String ch){}public Builder setSmallIcon(int i){return this;}public Builder setContentTitle(String s){return this;}public Builder setContentText(String s){return this;}public Builder setContentIntent(PendingIntent p){return this;}public Builder setOngoing(boolean b){return this;}public Builder addAction(Action a){return this;}public Notification build(){return new Notification();}}public static class Action{public static class Builder{public Builder(int i,String s,PendingIntent p){}public Action build(){return new Action();}}}}''',
'android/app/NotificationChannel.java':'''package android.app;public class NotificationChannel{public NotificationChannel(String a,String b,int c){}}''',
'android/app/NotificationManager.java':'''package android.app;public class NotificationManager{public static final int IMPORTANCE_LOW=2;public void createNotificationChannel(NotificationChannel c){}}''',
'android/app/PendingIntent.java':'''package android.app;import android.content.*;public class PendingIntent{public static final int FLAG_UPDATE_CURRENT=1,FLAG_IMMUTABLE=2;public static PendingIntent getActivity(Context c,int n,Intent i,int f){return new PendingIntent();}public static PendingIntent getService(Context c,int n,Intent i,int f){return new PendingIntent();}}''',
'android/R.java':'''package android;public class R{public static class drawable{public static final int ic_media_play=1,ic_media_pause=2;}}''',
'android/os/IBinder.java':'''package android.os;public interface IBinder{}''',
'android/os/Looper.java':'''package android.os;public class Looper{public static Looper getMainLooper(){return new Looper();}}''',
'android/os/Handler.java':'''package android.os;import java.util.*;public class Handler{public static List<Runnable> timers=new ArrayList<>();public Handler(Looper l){}public void post(Runnable r){r.run();}public void postDelayed(Runnable r,long delay){timers.add(r);}public void removeCallbacksAndMessages(Object o){timers.clear();}public static void expire(){List<Runnable> copy=new ArrayList<>(timers);timers.clear();for(Runnable r:copy)r.run();}}''',
'android/os/Bundle.java':'''package android.os;public class Bundle{public String getString(String key,String fallback){return "Test Piano";}}''',
'android/media/AudioManager.java':'''package android.media;public class AudioManager{public static final String PROPERTY_OUTPUT_SAMPLE_RATE="rate",PROPERTY_OUTPUT_FRAMES_PER_BUFFER="burst";public String getProperty(String s){return "48000";}}''',
'android/bluetooth/BluetoothDevice.java':'''package android.bluetooth;public class BluetoothDevice{}''',
'android/bluetooth/BluetoothAdapter.java':'''package android.bluetooth;public class BluetoothAdapter{public boolean enabled=true;public boolean isEnabled(){return enabled;}public BluetoothDevice getRemoteDevice(String address){if(address==null)throw new IllegalArgumentException();return new BluetoothDevice();}}''',
'android/bluetooth/BluetoothManager.java':'''package android.bluetooth;public class BluetoothManager{public final BluetoothAdapter adapter=new BluetoothAdapter();public BluetoothAdapter getAdapter(){return adapter;}}''',
'android/media/midi/MidiReceiver.java':'''package android.media.midi;public abstract class MidiReceiver{public abstract void onSend(byte[] d,int o,int n,long t); }''',
'android/media/midi/MidiDeviceInfo.java':'''package android.media.midi;public class MidiDeviceInfo{public static final int TYPE_USB=1,TYPE_BLUETOOTH=3;public static final String PROPERTY_NAME="name";public int id,type,outputs;public MidiDeviceInfo(int id,int type,int outputs){this.id=id;this.type=type;this.outputs=outputs;}public int getId(){return id;}public int getType(){return type;}public int getOutputPortCount(){return outputs;}public android.os.Bundle getProperties(){return new android.os.Bundle();}public PortInfo[] getPorts(){return outputs>0?new PortInfo[]{new PortInfo()}:new PortInfo[0];}public static class PortInfo{public static final int TYPE_OUTPUT=2;public int getType(){return TYPE_OUTPUT;}public int getPortNumber(){return 0;}}}''',
'android/media/midi/MidiOutputPort.java':'''package android.media.midi;import java.io.*;public class MidiOutputPort{public MidiReceiver receiver;public boolean closed;public void connect(MidiReceiver r){receiver=r;}public void disconnect(MidiReceiver r){receiver=null;}public void close()throws IOException{closed=true;}public void send(int... data){byte[] b=new byte[data.length];for(int i=0;i<data.length;i++)b[i]=(byte)data[i];if(receiver!=null)receiver.onSend(b,0,b.length,0);}}''',
'android/media/midi/MidiDevice.java':'''package android.media.midi;import java.io.*;public class MidiDevice{public final MidiDeviceInfo info;public final MidiOutputPort port=new MidiOutputPort();public boolean closed,failPort;public MidiDevice(int id,int type,int outputs){info=new MidiDeviceInfo(id,type,outputs);}public MidiDeviceInfo getInfo(){return info;}public MidiOutputPort openOutputPort(int n){return failPort?null:port;}public void close()throws IOException{closed=true;}}''',
'android/media/midi/MidiManager.java':'''package android.media.midi;import java.util.*;import android.bluetooth.*;import android.os.*;public class MidiManager{public interface OnDeviceOpenedListener{void onDeviceOpened(MidiDevice d);}public static class DeviceCallback{public void onDeviceAdded(MidiDeviceInfo i){}public void onDeviceRemoved(MidiDeviceInfo i){}}public final List<OnDeviceOpenedListener> pending=new ArrayList<>();public MidiDeviceInfo[] devices=new MidiDeviceInfo[0];public void registerDeviceCallback(DeviceCallback c,Handler h){}public void unregisterDeviceCallback(DeviceCallback c){}public MidiDeviceInfo[] getDevices(){return devices;}public void openDevice(MidiDeviceInfo info,OnDeviceOpenedListener l,Handler h){pending.add(l);}public void openBluetoothDevice(BluetoothDevice device,OnDeviceOpenedListener l,Handler h){pending.add(l);}public OnDeviceOpenedListener take(){return pending.remove(0);}}''',
'com/junliang/midibridge/AudioEngine.java':'''package com.junliang.midibridge;public class AudioEngine{public int downs,ups,panics;private boolean muted;public void event(int type,int id,int data){if(type==1)downs++;if(type==2)ups++;if(type==3)panics++;}public void start(int a,int b){}public void stop(){}public int sampleRate(){return 48000;}public void volume(float f){}public void muted(boolean b){muted=b;}public boolean isMuted(){return muted;}public void oneShot(boolean b){}public void profile(int n){}public void samples(WavData[] b){}}''',
'com/junliang/midibridge/MidiFilePlayer.java':'''package com.junliang.midibridge;public class MidiFilePlayer{public boolean running,paused,preparing;public MidiFilePlayer(BridgeService b){}public void load(){}public void start(boolean b){}public void stop(){}public void close(){}}''',
'com/junliang/midibridge/TouchService.java':'''package com.junliang.midibridge;public class TouchService{public static TouchService instance;public int downs,ups,clears;public void midiDown(int id,int ix){downs++;}public void midiUp(int id){ups++;}public void clearNotes(){clears++;}public void setArmed(boolean b){}public void refreshLocalMuteControl(){}}''',
'com/junliang/midibridge/MainActivity.java':'''package com.junliang.midibridge;public class MainActivity{}''',
'com/junliang/midibridge/Config.java':'''package com.junliang.midibridge;public class Config{public static void migrateFileTouch(Object o){}public static Prefs prefs(Object c){return new Prefs();}public static class Prefs{public int getInt(String k,int v){return v;}public boolean getBoolean(String k,boolean v){return v;}public float getFloat(String k,float v){return v;}public Prefs edit(){return this;}public Prefs putBoolean(String k,boolean v){return this;}public void apply(){}}}''',
'com/junliang/midibridge/WavData.java':'''package com.junliang.midibridge;import java.io.*;public class WavData{public float[] samples=new float[0];public static WavData read(InputStream i)throws IOException{return new WavData();}public WavData resample(int n){return this;}}''',
'com/junliang/midibridge/MidiInputChecks.java':r'''package com.junliang.midibridge;
import android.media.midi.*;import android.bluetooth.*;import android.content.*;import android.os.*;import java.lang.reflect.*;
import java.nio.file.Files;import java.util.concurrent.*;
public class MidiInputChecks{
 static int checks;static void check(boolean b,String why){checks++;if(!b)throw new AssertionError(why);}
 static void field(Object o,String n,Object value)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);f.set(o,value);}
 static void ble(BridgeService b){b.onStartCommand(new Intent().setAction("connect_ble").putExtra("bluetooth_address","00:11:22:33:44:55"),0,1);}
 static void disconnect(BridgeService b){b.onStartCommand(new Intent().setAction("disconnect_input"),0,1);}
 public static void main(String[] args)throws Exception{
  java.io.File logs=Files.createTempDirectory("bridge-midi").toFile();
  BridgeLog.LOG.start(logs,"input-checks");
  MidiManager m=new MidiManager();BluetoothManager bluetooth=new BluetoothManager();Context.services.put(Context.BLUETOOTH_SERVICE,bluetooth);
  BridgeService b=new BridgeService();field(b,"manager",m);BridgeService.instance=b;TouchService.instance=new TouchService();
  ble(b);check(m.pending.size()==1,"BLE open requested");MidiDevice d=new MidiDevice(1,3,1);m.take().onDeviceOpened(d);
  check(b.midiStatus.contains("已连接：蓝牙 MIDI"),"connected state");check(!d.closed,"device retained");
  d.port.send(0x90,60);check(b.noteCount==0,"fragment buffered");d.port.send(100,0xf8,62,100);check(b.noteCount==2,"running status and interleaved clock");
  check(TouchService.instance.downs==2&&b.audio.downs==2,"BLE routes to both existing outputs");
  d.port.send(0x90,60,0,0x80,62,0);check(b.audio.ups==2&&TouchService.instance.ups==2,"zero velocity and note-off release");
  MidiReceiver old=d.port.receiver;disconnect(b);check(d.closed&&d.port.closed,"disconnect closes device and port");
  int count=(int)b.noteCount;old.onSend(new byte[]{(byte)0x90,64,100},0,3,0);check(b.noteCount==count,"late old data ignored");
  ble(b);MidiManager.OnDeviceOpenedListener stale=m.take();ble(b);MidiManager.OnDeviceOpenedListener current=m.take();MidiDevice staleDevice=new MidiDevice(2,3,1);stale.onDeviceOpened(staleDevice);check(staleDevice.closed,"stale open callback closes resource");
  MidiDevice currentDevice=new MidiDevice(3,3,1);current.onDeviceOpened(currentDevice);check(!currentDevice.closed,"new connection survives stale result");Handler.expire();check(b.midiStatus.contains("已连接"),"successful connection not timed out");
  // Selecting USB replaces the BLE connection and uses the same receiver pipeline.
  m.devices=new MidiDeviceInfo[]{new MidiDeviceInfo(9,1,1)};b.onStartCommand(new Intent().putExtra("device",9),0,1);check(currentDevice.closed,"USB selection closes BLE");MidiDevice usb=new MidiDevice(9,1,1);m.take().onDeviceOpened(usb);check(b.midiStatus.contains("USB MIDI"),"USB route retained");usb.port.send(0x90,65,100);check(b.noteCount==count+1,"USB still receives notes");
  usb.port.send(0x99,60,100,0x90,12,100,61,100);
  check(b.noteCount==count+1,"filters do not reach sampler");
  TouchService.instance=null;usb.port.send(0x90,60,100);TouchService.instance=new TouchService();
  check(b.noteCount==count+2,"sampler works without accessibility");
  b.filePlayer=new MidiFilePlayer(b);b.filePlayer.paused=true;usb.port.send(0x90,64,100);b.filePlayer.paused=false;
  check(b.noteCount==count+2,"paused file prevents live input");
  ble(b);check(usb.closed,"BLE selection closes USB");MidiManager.OnDeviceOpenedListener timed=m.take();Handler.expire();check(b.midiStatus.contains("超时"),"pending open times out");MidiDevice late=new MidiDevice(10,3,1);timed.onDeviceOpened(late);check(late.closed,"late timeout callback closed");
  ble(b);m.take().onDeviceOpened(null);check(b.midiStatus.contains("打开失败"),"null open has failure status");Handler.expire();check(b.midiStatus.contains("打开失败"),"failure is not replaced by timeout");
  ble(b);MidiDevice noPorts=new MidiDevice(11,3,0);m.take().onDeviceOpened(noPorts);check(noPorts.closed&&b.midiStatus.contains("没有 MIDI 输出端口"),"no-output device rejected and closed");
  ble(b);MidiDevice busy=new MidiDevice(12,3,1);busy.failPort=true;m.take().onDeviceOpened(busy);check(busy.closed&&b.midiStatus.contains("端口"),"busy port rejected and closed");
  bluetooth.adapter.enabled=false;ble(b);check(m.pending.isEmpty()&&b.midiStatus.contains("开启蓝牙"),"disabled Bluetooth handled");bluetooth.adapter.enabled=true;
  ble(b);MidiManager.OnDeviceOpenedListener stopped=m.take();b.onDestroy();MidiDevice afterStop=new MidiDevice(13,3,1);stopped.onDeviceOpened(afterStop);check(afterStop.closed&&BridgeService.instance==null,"service stop invalidates pending open");
  check(TouchService.instance.clears>0,"disconnect clears mapped holds");CompletableFuture<String> ready=new CompletableFuture<>();BridgeLog.LOG.export("test",ready::complete);
  String s=ready.get(5,TimeUnit.SECONDS);
  check(s.contains("蓝牙 MIDI 已连接")&&s.contains("USB MIDI 已连接"),"both input paths logged");
  check(!s.contains("00:11:22")&&!s.contains("Test Piano"),"no device names or addresses");
  for(String why:new String[]{"无障碍未连接=1","文件占用=1","鼓通道=1","超音域=1","非自然音=1","连接超时","打开失败","端口连接失败"})
   check(s.contains(why),"missing log: "+why);
  for(java.io.File f:logs.listFiles())f.delete();logs.delete();
  System.out.println("PASS: "+checks+" production service input/connection/log assertions");
 }
}'''
}
for name,text in fixtures.items():
 p=SRC/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
CLASSES.mkdir(parents=True,exist_ok=True)
production=ROOT/'app/src/main/java/com/junliang/midibridge'
sources=[str(p) for p in SRC.rglob('*.java')]+[str(production/(n+'.java')) for n in ['BridgeService','MidiParser','NoteMap','BridgeLog']]
subprocess.run(['java','com.sun.tools.javac.Main','-source','8','-target','8','-d',str(CLASSES),*sources],check=True)
subprocess.run(['java','-cp',str(CLASSES),'com.junliang.midibridge.MidiInputChecks'],check=True)
