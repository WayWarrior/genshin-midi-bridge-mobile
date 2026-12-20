package com.junliang.midibridge;

import android.bluetooth.*;
import android.bluetooth.le.*;
import android.content.Context;
import android.os.*;
import java.util.*;

/** Foreground discovery only; BridgeService owns the connected MIDI device. */
public final class BleMidiScanner {
 public interface Listener { void changed(List<Entry> entries,String status); }
 public static final class Entry {
  public final String address;public String name;public boolean midi,paired;
  Entry(String address){this.address=address;}
  public String label(){return (name==null?"未命名 BLE 设备":name)+(midi?" · MIDI 广播":" · 未确认 MIDI")+(paired?" · 已配对":"")+" · "+address.substring(Math.max(0,address.length()-5));}
 }
 private final BluetoothAdapter adapter;
 private final Handler main=new Handler(Looper.getMainLooper());
 private final Listener listener;
 private final LinkedHashMap<String,Entry> found=new LinkedHashMap<>();
 private BluetoothLeScanner scanner;private ScanCallback callback;
 private int generation;private String status="尚未扫描";
 private final ParcelUuid midiUuid=ParcelUuid.fromString("03b80e5a-ede8-4b33-a751-6ce34ec4c700");
 public BleMidiScanner(Context context,Listener listener){
  BluetoothManager bm=(BluetoothManager)context.getSystemService(Context.BLUETOOTH_SERVICE);
  adapter=bm==null?null:bm.getAdapter();this.listener=listener;
 }
 private void publish(){listener.changed(new ArrayList<>(found.values()),status);}
 private boolean add(BluetoothDevice device,String name,boolean midi,boolean paired){
  if(device==null)return false;String address=device.getAddress();Entry e=found.get(address);
  boolean changed=e==null;
  if(e==null){e=new Entry(address);found.put(address,e);}
  if(name!=null&&!name.isEmpty()&&!Objects.equals(e.name,name)){e.name=name;changed=true;}
  if(midi&&!e.midi){e.midi=true;changed=true;}if(paired&&!e.paired){e.paired=true;changed=true;}
  return changed;
 }
 public void start(){
  stop();found.clear();final int token=generation;
  try{
   if(adapter==null){status="设备不支持蓝牙";publish();return;}
   if(!adapter.isEnabled()){status="请先在系统设置里开启蓝牙，再点扫描";publish();return;}
   for(BluetoothDevice device:adapter.getBondedDevices())add(device,device.getName(),false,true);
   scanner=adapter.getBluetoothLeScanner();if(scanner==null){status="BLE 扫描不可用";publish();return;}
   callback=new ScanCallback(){
    @Override public void onScanResult(int type,ScanResult result){main.post(()->accept(token,result));}
    @Override public void onBatchScanResults(List<ScanResult> results){main.post(()->{for(ScanResult result:results)accept(token,result);});}
    @Override public void onScanFailed(int error){main.post(()->{if(token==generation){stop();status="扫描失败（"+error+"），稍后重试";publish();}});}
   };
   status="正在扫描（12 秒）…可直接选择设备连接";publish();
   // Do not filter by service UUID: some MIDI keyboards omit it from advertisements.
   scanner.startScan(null,new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(),callback);
   main.postDelayed(()->{if(token==generation){stop();status="扫描完成，共 "+found.size()+" 个设备；未标注 MIDI 也可尝试连接";publish();}},12000);
  }catch(SecurityException e){stop();status="权限不足，请允许附近设备权限；Android 11 及以下还需定位权限和定位开关";publish();}
  catch(Exception e){stop();status="无法扫描："+e.getMessage();publish();}
 }
 private void accept(int token,ScanResult result){
  if(token!=generation)return;
  try{ScanRecord record=result.getScanRecord();String name=record==null?null:record.getDeviceName();
   if(name==null)name=result.getDevice().getName();
   boolean midi=record!=null&&record.getServiceUuids()!=null&&record.getServiceUuids().contains(midiUuid);
   if(add(result.getDevice(),name,midi,false))publish();
  }catch(SecurityException ignored){}
 }
 public void stop(){
  generation++;main.removeCallbacksAndMessages(null);
  if(scanner!=null&&callback!=null)try{scanner.stopScan(callback);}catch(Exception ignored){}
  scanner=null;callback=null;
 }
 public void pause(){boolean scanning=callback!=null;stop();if(scanning){status="扫描已停止，可重新扫描；已连接的 MIDI 由后台服务保持";publish();}}
 public void close(){stop();}
}
