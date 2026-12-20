package com.junliang.midibridge;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.concurrent.*;

/**
 * Local flight recorder. Producers only increment counters or enqueue short, app-defined
 * messages. Never pass exception text, window titles, device names, raw MIDI or URIs.
 * Disk and date formatting are confined to the single writer.
 */
final class BridgeLog {
 enum Count {
  INPUT("起音"), UP("松键"), FILTER_FILE("文件占用"), FILTER_DRUM("鼓通道"), FILTER_RANGE("超音域"),
  FILTER_BLACK("非自然音"), MAPPED("音高有效"), NO_SERVICE("无障碍未连接"), OFF("映射未开"),
  SETUP("校准或声音操作中"), BLOCKED("触控释放或文件占用"), ROUTED("进入实时触控"),
  DUPLICATE("重复按下"), FULL("超限"), QUEUE("队列满"), LATE("点按过期"), CLEARED("清除待发"),
  TAP("点按批"), HOLD("长按批"), RECONNECT("兼容重接"), FILE("文件批"), SUBMITTED("系统接收起音"),
  COMPLETE("完成批"), DONE("系统完成起音"), CANCEL("取消批"), REJECT("拒绝批"),
  TIMEOUT("超时批"), ERROR("提交异常"), STALE("过期回调");
  final String name;
  Count(String name){this.name=name;}
 }
 static final BridgeLog LOG=new BridgeLog();
 static final int MAX_FILE=96*1024,MAX_PENDING=192;
 private final ScheduledExecutorService writer=Executors.newSingleThreadScheduledExecutor(r->{
  Thread t=new Thread(r,"BridgeDiagnostics");t.setDaemon(true);return t;
 });
 private final ArrayDeque<Entry> queue=new ArrayDeque<>();
 private final Count[] kinds=Count.values();
 private final long[] counters=new long[kinds.length],attempt=new long[kinds.length];
 private boolean scheduled,dirty,hasAttempt,active;
 private int lost,serial;private long revision,startTime;
 private String heading="",result="",lastIssue="";
 private File current,older,summary;
 private volatile boolean diskError;
 private static final class Entry {
  final long time=System.currentTimeMillis();final String line;
  Entry(String line){this.line=line;}
 }
 static String safe(String line){
  if(line==null)return "-";
  return line.substring(0,Math.min(360,line.length())).replace('\r',' ').replace('\n',' ').replace('\t',' ');
 }
 synchronized void start(File dir,String header){
  if(current!=null)return;
  current=new File(dir,"bridge-current.txt");older=new File(dir,"bridge-previous.txt");
  summary=new File(dir,"bridge-last.txt");heading=safe(header);
  event("应用启动 "+heading);
 }
 private void schedule(long delay){
  if(current==null||scheduled)return;
  scheduled=true;writer.schedule(()->flush(true),delay,TimeUnit.MILLISECONDS);
 }
 private void enqueue(String line){
  if(queue.size()>=MAX_PENDING){queue.removeFirst();lost++;}
  queue.addLast(new Entry(safe(line)));
 }
 private void collect(){
  if(!dirty)return;
  StringBuilder line=new StringBuilder("间隔统计");
  for(Count c:kinds){
   int i=c.ordinal();
   if(counters[i]!=0){line.append(' ').append(c.name).append('=').append(counters[i]);counters[i]=0;}
  }
  enqueue(line.toString());dirty=false;
 }
 synchronized void event(String line){enqueue(line);schedule(180);}
 synchronized void count(Count key){add(key,1);}
 synchronized void add(Count key,int n){
  if(n<=0)return;
  counters[key.ordinal()]+=n;dirty=true;
  if(active)attempt[key.ordinal()]+=n;
  schedule(1000);
 }
 synchronized void arm(String mode,String details){
  collect();Arrays.fill(attempt,0);hasAttempt=true;active=true;startTime=System.currentTimeMillis();
  result="第"+(++serial)+"次开启："+safe(mode);lastIssue="";
  event("映射 "+result+" "+details);
 }
 synchronized void refused(String why){
  if(active){issue(why);return;}
  collect();Arrays.fill(attempt,0);hasAttempt=true;startTime=System.currentTimeMillis();
  result="第"+(++serial)+"次尝试未开启："+safe(why);lastIssue="";
  event(result);
 }
 synchronized void issue(String detail){
  lastIssue=safe(detail);
  event("异常 "+lastIssue);
 }
 synchronized void stop(String reason){
  if(!active)return;
  collect();active=false;result+="；"+safe(reason);event("映射结束 "+description());
 }
 synchronized String description(){
  if(!hasAttempt)return "本次启动后还没点过「开启映射」";
  return result+" | 收到起音 "+get(Count.INPUT)+" → 音高有效 "+get(Count.MAPPED)
   +" → 进入触控 "+get(Count.ROUTED)+" → 系统接收 "+get(Count.SUBMITTED)+" → 系统完成 "+get(Count.DONE)
   +" | 取消 "+get(Count.CANCEL)+" / 拒绝 "+get(Count.REJECT)+" / 超时 "+get(Count.TIMEOUT)
   +" / 异常 "+get(Count.ERROR)+(lastIssue.isEmpty()?"":" | 最近问题："+lastIssue);
 }
 private long get(Count c){return attempt[c.ordinal()];}
 synchronized String display(){
  return description()+(diskError?"\n日志写入异常，请检查剩余空间":"");
 }
 static String packageTag(String name,String bound){
  if(name==null||name.isEmpty())return "未知";
  switch(name){
   case "com.miHoYo.Yuanshen":return "原神国服";
   case "com.miHoYo.GenshinImpact":return "原神国际服";
   case "com.miHoYo.bilibili":case "com.miHoYo.Yuanshen.bilibili":return "原神B服";
   case "com.junliang.midibridge":return "双路桥";
   case "android":case "com.android.systemui":case "[系统窗口]":return "系统";
   default:return name.equals(bound)?"自定义目标":"其他";
  }
 }
 private static String timestamp(long time){
  return new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS",Locale.ROOT).format(new Date(time));
 }
 private void flush(boolean timed){
  ArrayList<Entry> entries;String state;long time,version;
  synchronized(this){
   if(timed)scheduled=false;
   collect();
   if(lost>0){int skipped=lost;lost=0;if(queue.size()>=MAX_PENDING){queue.removeFirst();skipped++;}enqueue("日志繁忙，已略过 "+skipped+" 行");}
   entries=new ArrayList<>(queue);queue.clear();state=hasAttempt?description():null;time=startTime;version=revision;
  }
  if(entries.isEmpty())return;
  try{
   StringBuilder batch=new StringBuilder();
   for(Entry e:entries)batch.append(timestamp(e.time)).append("  ").append(e.line).append('\n');
   byte[] data=batch.toString().getBytes(StandardCharsets.UTF_8);
   if(data.length>MAX_FILE){int from=data.length-MAX_FILE;while(from<data.length&&data[from++]!='\n'){}data=Arrays.copyOfRange(data,from,data.length);}
   if(current.length()+data.length>MAX_FILE)
    Files.move(current.toPath(),older.toPath(),StandardCopyOption.REPLACE_EXISTING);
   try(FileOutputStream out=new FileOutputStream(current,true)){out.write(data);}
   if(state!=null)try(FileOutputStream out=new FileOutputStream(summary)){
    out.write((timestamp(time)+"  "+state+"\n").getBytes(StandardCharsets.UTF_8));
   }
   synchronized(this){if(revision==version)diskError=false;}
  }catch(IOException|RuntimeException failure){diskError=true;}
 }
 private static String read(File file)throws IOException{
  if(!file.exists())return "";
  if(file.length()>MAX_FILE)return "[日志过长，已略过]\n";
  return new String(Files.readAllBytes(file.toPath()),StandardCharsets.UTF_8);
 }
 interface Report {void ready(String report);}
 /** The callback runs on the writer thread. A null result means the export could not be read. */
 synchronized void export(String snapshot,Report callback){
  writer.execute(()->{
   flush(false);
   String text;
   try{
    String last=read(summary);
    text="原琴 MIDI 双路桥 · 映射诊断\n"+heading+"  导出时间："+timestamp(System.currentTimeMillis())
     +"\n最近一次开启（含上次进程）："+(last.isEmpty()?"暂无记录\n":last)
     +"导出时（打开菜单或切回应用可暂停映射）："+safe(snapshot)
     +"\n系统完成指系统手势回调，不代表游戏已响应。接收和完成按起音计；取消、拒绝、超时、异常按批计。"
     +"\n长按续接可不含新起音，兼容重接可增加起音；间隔统计为分段增量。"
     +(diskError?"\n提示：部分日志写入失败。":"")
     +"\n\n按时间先后排列（设备本地时间）\n"+read(older)+read(current);
   }catch(IOException|RuntimeException failure){text=null;}
   callback.ready(text);
  });
 }
 synchronized void clear(Runnable success,Runnable failure){
  revision++;hasAttempt=active=dirty=false;lastIssue=result="";queue.clear();lost=serial=0;
  Arrays.fill(counters,0);Arrays.fill(attempt,0);
  writer.execute(()->{
   try{
    for(File f:new File[]{current,older,summary})Files.deleteIfExists(f.toPath());
    diskError=false;
   }catch(IOException|RuntimeException e){diskError=true;failure.run();return;}
   success.run();
  });
 }
}
