package com.junliang.midibridge;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.*;
import android.widget.Toast;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** Initiated only by a user's tap. No network, no storage permission, no captured screen. */
final class LogActions {
 static final int SAVE_TXT=78;
 private static final Handler UI=new Handler(Looper.getMainLooper());
 private static String state(Context c){
  TouchService t=TouchService.instance;
  BridgeService b=BridgeService.instance;
  SharedPreferences p=Config.prefs(c);
  return "无障碍="+(t!=null)+" 映射="+(t!=null&&t.armed)
   +" 后台音源="+(b!=null&&b.audio.isRunning())+" 输入="+(b==null?"无":b.inputState)
   +" 静音="+p.getBoolean("local_muted",false)+" 音量="+Math.round(p.getFloat("volume",.65f)*100)
   +" 已存校准="+p.getInt("width",0)+"x"+p.getInt("height",0)
   +" 复用通过="+Config.reusePassed(c)+" 文件占用="+(b!=null&&b.filePlayer!=null&&
      (b.filePlayer.running||b.filePlayer.paused||b.filePlayer.preparing));
 }
 private static void toast(Context app,String message){
  UI.post(()->Toast.makeText(app,message,Toast.LENGTH_LONG).show());
 }
 static void share(Context origin){
  Context app=origin.getApplicationContext();
  BridgeLog.LOG.export(state(app),text->{
   if(text==null){toast(app,"日志读取失败，请检查存储空间");return;}
   final Uri uri;
   try{uri=LogProvider.snapshot(app,text);}
   catch(IOException|RuntimeException e){toast(app,"无法生成分享文件，可在 04 · 设置里另存日志");return;}
   UI.post(()->{
    Intent send=new Intent(Intent.ACTION_SEND).setType("text/plain")
     .putExtra(Intent.EXTRA_STREAM,uri).putExtra(Intent.EXTRA_SUBJECT,"原琴 MIDI 诊断日志")
     .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    send.setClipData(ClipData.newRawUri("原琴 MIDI 诊断日志",uri));
    Intent chooser=Intent.createChooser(send,"分享诊断日志");
    if(!(origin instanceof Activity))chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    try{origin.startActivity(chooser);}
    catch(RuntimeException e){toast(app,"未能打开分享，请在 04 · 设置里另存日志");}
   });
  });
 }
 static void pick(Activity activity){
  Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
   .setType("text/plain").putExtra(Intent.EXTRA_TITLE,"GenshinMidi_Log_"+new java.text.SimpleDateFormat("yyyyMMdd_HHmmss",java.util.Locale.ROOT).format(new java.util.Date())+".txt");
  try{activity.startActivityForResult(intent,SAVE_TXT);}
  catch(RuntimeException e){toast(activity.getApplicationContext(),"没有可用的文件选择器，请点分享诊断日志");}
 }
 static void save(Context c,Uri uri){
  Context app=c.getApplicationContext();
  BridgeLog.LOG.export(state(app),text->{
   if(text==null){toast(app,"日志读取失败，请检查存储空间");return;}
   try(OutputStream out=app.getContentResolver().openOutputStream(uri,"wt")){
    if(out==null)throw new IOException();
    out.write(text.getBytes(StandardCharsets.UTF_8));
   }catch(IOException|RuntimeException e){toast(app,"保存失败，请换一个位置或直接分享");return;}
   toast(app,"诊断日志已保存，可将 TXT 发给排查人员");
  });
 }
 static void clear(Context c){
  Context app=c.getApplicationContext();
  BridgeLog.LOG.clear(()->{
   try{LogProvider.prune(app,true);toast(app,"已清空本机日志，将继续记录新事件");}
   catch(IOException|RuntimeException e){toast(app,"日志已清空，但有分享缓存未删除");}
  },()->toast(app,"清空失败，请检查存储空间"));
 }
}
